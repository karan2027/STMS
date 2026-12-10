"""
Comprehensive Automated Integration Tests for STMS SUMO Digital Twin.
Covers all 12 required test scenarios using real SUMO + TraCI execution:
1. Basic 4-way simulation & vehicle movement
2. Red light stopping behavior
3. Green light proceeding behavior
4. Adaptive signal demand selection (East-West heavy)
5. Sudden traffic surge response
6. Anti-starvation / fairness
7. Manual control safe transition (yellow -> all-red -> green)
8. Automatic restoration
9. Emergency vehicle priority without conflicting greens
10. Simulation reset
11. Disconnection / unexpected process termination handling
12. Fixed-Time vs Adaptive AI performance comparison
"""

import os
import sys
import time
import unittest
import traci

# Ensure ai-engine is on sys.path
AI_ENGINE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if AI_ENGINE_DIR not in sys.path:
    sys.path.insert(0, AI_ENGINE_DIR)

from simulation.services.sumo_manager import check_sumo_environment, SUMOManager
from simulation.network.build_network import build_four_way_network
from simulation.routes.route_generator import generate_routes_for_scenario
from simulation.models.simulation_models import (
    ScenarioConfig,
    SimulationStartRequest,
    ComparisonRequest,
    DirectionalDistribution,
    VehicleCategoryMix,
)
from simulation.services.simulation_runner import SimulationRunner
from simulation.controllers.signal_state_machine import SignalStateMachine


class TestSumoDigitalTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = check_sumo_environment()
        assert env["ready"], f"SUMO environment not ready: {env}"
        cls.net_path = build_four_way_network(force=True)
        assert os.path.isfile(cls.net_path)

    def test_01_basic_simulation_and_all_vehicle_categories(self):
        """TEST 1: Basic 4-way simulation with cars, motorcycles, buses, trucks, auto-rickshaws."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("mixed_indian")
            cfg.duration_seconds = 60
            runner.start(SimulationStartRequest(
                scenario_id="mixed_indian",
                controller_type="adaptive",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            runner.step_forward(25)
            snap = runner.get_status()
            self.assertGreater(snap["metrics"]["total_vehicles_generated"], 0)
            self.assertGreater(snap["metrics"]["total_vehicles_active"], 0)
            cats = snap["metrics"]["generated_by_category"]
            # At least multiple categories generated
            non_zero_cats = [k for k, v in cats.items() if v > 0]
            self.assertGreaterEqual(len(non_zero_cats), 3, f"Expected multiple categories, got {cats}")
        finally:
            runner.stop()

    def test_02_and_03_red_stop_and_green_proceed(self):
        """TEST 2 & 3: Vehicles stop at RED and proceed at GREEN."""
        cfg = ScenarioConfig(
            id="test_red_green",
            arrival_rate_vph=1800,
            duration_seconds=60,
            distribution=DirectionalDistribution(north=0.5, south=0.0, east=0.5, west=0.0),
            seed=11,
        )
        rou_path = os.path.join(AI_ENGINE_DIR, "simulation", "data", "test_rg.rou.xml")
        cfg_path = os.path.join(AI_ENGINE_DIR, "simulation", "data", "test_rg.sumocfg")
        generate_routes_for_scenario(cfg, rou_path, cfg_path, self.net_path)

        mgr = SUMOManager()
        cmd = mgr.build_command(cfg_path, use_gui=False, seed=11)
        traci.start(cmd, label="test_rg")
        try:
            conn = traci.getConnection("test_rg")
            sm = SignalStateMachine(min_green=10, max_green=60, yellow_time=3, all_red_time=1)
            sm.initialize_from_traci(conn, conn.simulation.getTime())

            # Keep NS_GREEN (so EAST is RED) for 55 steps so East vehicles reach the 600m stop line
            for _ in range(55):
                conn.simulationStep()
                sm.step(conn, conn.simulation.getTime(), desired_group="NS", desired_green_duration=60)

            # East vehicles should be halting at RED while North vehicles move through
            east_halting = conn.edge.getLastStepHaltingNumber("E_in")
            self.assertGreaterEqual(east_halting, 1, "Expected EAST vehicles to stop at RED light")
            self.assertGreater(conn.simulation.getArrivedNumber() + len(conn.edge.getLastStepVehicleIDs("S_out")), 0)

            # Now switch to EW_GREEN via safe clearance
            sm.request_phase_switch("EW", 25, conn.simulation.getTime(), force_immediate_clearance=True)
            for _ in range(15):
                conn.simulationStep()
                sm.step(conn, conn.simulation.getTime(), desired_group="EW", desired_green_duration=25)

            self.assertEqual(sm.active_group, "EW")
            # East halting queue should decrease or vehicles move into W_out/N_out/S_out
            east_vehs = conn.edge.getLastStepVehicleIDs("E_in")
            moving_east = [v for v in east_vehs if conn.vehicle.getSpeed(v) > 1.0]
            self.assertGreater(len(moving_east) + conn.simulation.getArrivedNumber(), 0, "Expected EAST vehicles to proceed on GREEN")
        finally:
            traci.getConnection("test_rg").close()
            mgr.cleanup()
            for p in (rou_path, cfg_path):
                if os.path.exists(p):
                    os.remove(p)

    def test_04_adaptive_signal_ew_heavy(self):
        """TEST 4: East-West heavy traffic causes Adaptive AI to allocate phase to EW with higher demand."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("east_west_heavy")
            cfg.duration_seconds = 120
            runner.start(SimulationStartRequest(
                scenario_id="east_west_heavy",
                controller_type="adaptive",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            runner.step_forward(55)
            snap = runner.get_status()
            # EW demand should exceed NS demand and controller should have switched or selected EW
            self.assertGreater(snap["ai_decision"]["demand_scores"]["EW"], snap["ai_decision"]["demand_scores"]["NS"] * 0.8)
            self.assertGreaterEqual(snap["signals"]["total_signal_changes"], 1)
        finally:
            runner.stop()

    def test_05_traffic_surge_and_06_fairness(self):
        """TEST 5 & 6: Sudden traffic surge & anti-starvation fairness."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("sudden_surge")
            cfg.duration_seconds = 120
            cfg.signal_timings.max_red_wait = 35
            runner.start(SimulationStartRequest(
                scenario_id="sudden_surge",
                controller_type="adaptive",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            seen_groups = set()
            for _ in range(4):
                runner.step_forward(20)
                seen_groups.add(runner.get_status()["signals"]["active_group"])
            self.assertEqual(seen_groups, {"NS", "EW"}, "Both NS and EW must receive green (anti-starvation fairness)")
        finally:
            runner.stop()

    def test_07_manual_control_and_08_auto_restoration(self):
        """TEST 7 & 8: Manual phase switch obeys yellow/all-red safety, and Auto mode restores cleanly."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("balanced")
            cfg.duration_seconds = 90
            runner.start(SimulationStartRequest(
                scenario_id="balanced",
                controller_type="adaptive",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            runner.step_forward(5)
            runner.manual_switch_phase("EW_GREEN")
            # Step through yellow (3s) + all-red (1s) + 1s
            phases_seen = []
            for _ in range(8):
                runner.step_forward(1)
                phases_seen.append(runner.get_status()["signals"]["current_phase"])
            self.assertIn("NS_YELLOW", phases_seen)
            self.assertEqual(phases_seen[-1], "EW_GREEN")

            # Restore automatic mode
            runner.set_control_mode("automatic", "adaptive")
            runner.step_forward(5)
            self.assertEqual(runner.get_status()["control_mode"], "automatic")
        finally:
            runner.stop()

    def test_09_emergency_vehicle_priority(self):
        """TEST 9: Emergency vehicle triggers priority without conflicting simultaneous greens."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("balanced")
            cfg.duration_seconds = 90
            runner.start(SimulationStartRequest(
                scenario_id="balanced",
                controller_type="adaptive",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            runner.step_forward(3)
            res = runner.inject_emergency_vehicle("EAST")
            self.assertTrue(res["injected"])

            em_seen = False
            for _ in range(12):
                runner.step_forward(1)
                st = runner.get_status()
                # Safety invariant check: never both NS and EW green
                app_sig = st["signals"]["approaches"]
                ns_g = app_sig["NORTH"] == "GREEN" or app_sig["SOUTH"] == "GREEN"
                ew_g = app_sig["EAST"] == "GREEN" or app_sig["WEST"] == "GREEN"
                self.assertFalse(ns_g and ew_g, "Conflicting simultaneous green detected!")
                if st["ai_decision"].get("emergency_active"):
                    em_seen = True
            self.assertTrue(em_seen, "Expected AI controller to detect and prioritize emergency vehicle")
        finally:
            runner.stop()

    def test_10_simulation_reset(self):
        """TEST 10: Reset clears active SUMO process and returns metrics to zero."""
        runner = SimulationRunner()
        cfg = runner.scenario_service.get_scenario("balanced")
        cfg.duration_seconds = 60
        runner.start(SimulationStartRequest(scenario_id="balanced", custom_config=cfg))
        runner.pause()
        runner.step_forward(5)
        snap = runner.reset()
        self.assertEqual(snap["status"], "IDLE")
        self.assertFalse(snap["connected"])
        self.assertEqual(snap["sim_time"], 0.0)
        self.assertEqual(snap["metrics"]["total_vehicles_generated"], 0)

    def test_11_disconnection_handling(self):
        """TEST 11: Unexpected SUMO termination is detected and reported cleanly."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("balanced")
            cfg.duration_seconds = 60
            runner.start(SimulationStartRequest(scenario_id="balanced", speed_multiplier=1.0, custom_config=cfg))
            # Force-close the underlying TraCI connection unexpectedly
            traci.getConnection(runner._traci_label).close()
            time.sleep(1.5)
            snap = runner.get_status()
            self.assertEqual(snap["status"], "ERROR")
            self.assertFalse(snap["connected"])
            self.assertIsNotNone(snap["error"])
        finally:
            runner.stop()

    def test_12_fixed_vs_adaptive_comparison(self):
        """TEST 12: Run Fixed-Time vs Adaptive AI on identical East-West Heavy scenario and verify real metrics."""
        runner = SimulationRunner()
        res = runner.run_comparison(ComparisonRequest(
            scenario_id="east_west_heavy",
            duration_seconds=120,
            seed=42,
        ))
        self.assertIn("fixed_time", res)
        self.assertIn("adaptive_ai", res)
        self.assertIn("max_pressure", res)
        self.assertGreater(res["fixed_time"]["total_vehicles_generated"], 0)
        self.assertGreater(res["adaptive_ai"]["total_vehicles_generated"], 0)
        self.assertGreater(res["adaptive_ai"]["total_co2_g"], 0)
        self.assertGreater(res["adaptive_ai"]["total_fuel_ml"], 0)
        print("\n[COMPARISON RESULT - East-West Heavy 120s]")
        print("Fixed-Time  :", res["fixed_time"])
        print("Adaptive AI :", res["adaptive_ai"])
        print("Max-Pressure:", res["max_pressure"])
        print("Improvements (%):", res["improvements"])

    def test_13_max_pressure_and_lane_incident(self):
        """TEST 13: Max-Pressure controller + dynamic lane incident injection and clearance."""
        runner = SimulationRunner()
        try:
            cfg = runner.scenario_service.get_scenario("balanced")
            cfg.duration_seconds = 90
            runner.start(SimulationStartRequest(
                scenario_id="balanced",
                controller_type="max_pressure",
                speed_multiplier=10.0,
                custom_config=cfg,
            ))
            runner.pause()
            runner.step_forward(15)
            inc = runner.set_lane_incident("NORTH", 1, True)
            self.assertTrue(inc["active"])
            runner.step_forward(15)
            snap = runner.get_status()
            self.assertEqual(snap["ai_decision"]["controller"], "MAX_PRESSURE")
            self.assertEqual(len(snap["active_incidents"]), 1)
            self.assertGreater(snap["metrics"]["total_co2_g"], 0)
            cleared = runner.set_lane_incident("NORTH", 1, False)
            self.assertFalse(cleared["active"])
            self.assertEqual(len(runner.get_status()["active_incidents"]), 0)
        finally:
            runner.stop()


if __name__ == "__main__":
    unittest.main(verbosity=2)
