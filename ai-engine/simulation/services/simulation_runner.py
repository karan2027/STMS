"""
Simulation Runner & Session Manager.
Orchestrates SUMO + TraCI stepping, Fixed-Time vs Adaptive AI control,
Manual Override, Speed Control (0.5x - 20x), Live Time-Series Charts,
Session History Persistence, and Headless Comparison Benchmarks.
"""

import json
import os
import time
import uuid
import threading
import logging
from collections import deque
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

import traci

from simulation.models.simulation_models import (
    ScenarioConfig,
    SimulationStartRequest,
    ComparisonRequest,
)
from simulation.network.build_network import build_four_way_network
from simulation.routes.route_generator import generate_routes_for_scenario, APPROACH_ROUTES
from simulation.services.sumo_manager import SUMOManager, check_sumo_environment
from simulation.services.traci_service import TraCITelemetryCollector
from simulation.services.scenario_service import ScenarioService
from simulation.controllers.signal_state_machine import SignalStateMachine
from simulation.controllers.fixed_time_controller import FixedTimeController
from simulation.controllers.adaptive_controller import SumoAdaptiveController
from simulation.controllers.max_pressure_controller import MaxPressureController

logger = logging.getLogger("SimulationRunner")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
SESSIONS_HISTORY_FILE = os.path.join(DATA_DIR, "sessions_history.json")


class SimulationRunner:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.scenario_service = ScenarioService()
        self.sumo_manager = SUMOManager()
        self.collector = TraCITelemetryCollector()

        self._lock = threading.RLock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Session State
        self.session_id: Optional[str] = None
        self.status: str = "IDLE"  # IDLE, RUNNING, PAUSED, COMPLETED, STOPPED, ERROR
        self.error_message: Optional[str] = None
        self.controller_type: str = "adaptive"  # adaptive | fixed
        self.control_mode: str = "automatic"    # automatic | manual
        self.speed_multiplier: float = 1.0
        self.use_gui: bool = False
        self.scenario_config: ScenarioConfig = self.scenario_service.get_scenario("balanced")
        self.started_at_iso: Optional[str] = None
        self.real_elapsed_seconds: float = 0.0
        self._last_wall_time: Optional[float] = None

        # Controllers
        self.state_machine: Optional[SignalStateMachine] = None
        self.fixed_controller: Optional[FixedTimeController] = None
        self.adaptive_controller: Optional[SumoAdaptiveController] = None
        self.max_pressure_controller: Optional[MaxPressureController] = None
        self.active_incidents: List[Dict[str, Any]] = []

        # Live Snapshots & Bounded Chart Buffer
        self.latest_snapshot: Dict[str, Any] = self._empty_snapshot()
        self.chart_history: deque = deque(maxlen=300)
        self.sessions_history: List[Dict[str, Any]] = self._load_history()

        # Manual control target
        self._manual_target_group: Optional[str] = None
        self._traci_label: str = "stms_sim"

    def _empty_snapshot(self) -> Dict[str, Any]:
        return {
            "session_id": None,
            "status": "IDLE",
            "connected": False,
            "sim_time": 0.0,
            "real_elapsed_seconds": 0.0,
            "speed_multiplier": self.speed_multiplier,
            "controller_type": self.controller_type,
            "control_mode": self.control_mode,
            "scenario": self.scenario_config.model_dump() if self.scenario_config else {},
            "approaches": {
                d: {
                    "vehicle_count": 0, "waiting_count": 0, "queue_length_m": 0.0,
                    "average_speed_ms": 0.0, "average_speed_kmh": 0.0,
                    "average_waiting_time": 0.0, "max_waiting_time": 0.0,
                    "density_level": "LOW", "density_veh_per_km": 0.0,
                    "congestion_level": "LOW", "arrival_rate_vph": 0.0, "has_emergency": False,
                }
                for d in ["NORTH", "SOUTH", "EAST", "WEST"]
            },
            "signals": {
                "tls_id": "J0",
                "current_phase": "NS_GREEN",
                "active_group": "NS",
                "ns_signal": "RED",
                "ew_signal": "RED",
                "approaches": {"NORTH": "RED", "SOUTH": "RED", "EAST": "RED", "WEST": "RED"},
                "remaining_seconds": 0.0,
                "elapsed_seconds": 0.0,
                "target_duration": 0.0,
                "actual_ryg_state": "",
                "last_change_sim_time": 0.0,
                "total_signal_changes": 0,
                "average_green_duration": 0.0,
                "next_expected_phase": "EW_GREEN",
            },
            "ai_decision": {
                "controller": "ADAPTIVE_AI",
                "selected_group": "NS",
                "allocated_green": 15.0,
                "reason": "Simulation idle. Press Start Simulation to begin.",
                "demand_scores": {"NS": 0.0, "EW": 0.0},
                "emergency_active": False,
            },
            "metrics": {
                "total_vehicles_generated": 0,
                "total_vehicles_active": 0,
                "total_vehicles_completed": 0,
                "total_vehicles_waiting": 0,
                "active_by_category": {},
                "generated_by_category": {},
                "average_speed_kmh": 0.0,
                "average_waiting_time": 0.0,
                "max_waiting_time": 0.0,
                "average_queue_length_m": 0.0,
                "max_queue_length_m": 0.0,
                "congestion_percentage": 0.0,
                "throughput_vph": 0.0,
                "total_stops": 0,
            },
            "vehicles": [],
            "error": None,
        }

    def _load_history(self) -> List[Dict[str, Any]]:
        if os.path.exists(SESSIONS_HISTORY_FILE):
            try:
                with open(SESSIONS_HISTORY_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data[-100:]
            except Exception:
                pass
        return []

    def _save_session_record(self, final_status: str):
        if not self.session_id:
            return
        sim_time = self.latest_snapshot.get("sim_time", 0.0)
        summary = self.collector.get_summary_report(sim_time)
        sig_status = self.state_machine.get_status(sim_time) if self.state_machine else {}
        record = {
            "session_id": self.session_id,
            "scenario_id": self.scenario_config.id,
            "scenario_name": self.scenario_config.name,
            "controller_type": self.controller_type,
            "control_mode": self.control_mode,
            "status": final_status,
            "started_at": self.started_at_iso,
            "ended_at": datetime.now(timezone.utc).isoformat(),
            "real_elapsed_seconds": round(self.real_elapsed_seconds, 1),
            "total_signal_changes": sig_status.get("total_signal_changes", 0),
            "average_green_duration": sig_status.get("average_green_duration", 0.0),
            "summary": summary,
            "error": self.error_message,
        }
        self.sessions_history.insert(0, record)
        self.sessions_history = self.sessions_history[:100]
        try:
            with open(SESSIONS_HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.sessions_history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to persist session history: {e}")

    def _close_traci(self):
        try:
            conn = traci.getConnection(self._traci_label)
            conn.close()
        except Exception:
            pass
        self.sumo_manager.cleanup()

    def start(self, req: SimulationStartRequest) -> Dict[str, Any]:
        with self._lock:
            if self.status in ("RUNNING", "PAUSED"):
                self.stop()

            env = check_sumo_environment()
            if not env["ready"]:
                raise RuntimeError(
                    f"SUMO environment is not ready: {env.get('traci_error') or 'SUMO binary missing'}"
                )

            cfg = req.custom_config or self.scenario_service.get_scenario(req.scenario_id)
            if not cfg:
                raise ValueError(f"Scenario '{req.scenario_id}' not found.")

            self.scenario_config = cfg
            self.controller_type = req.controller_type.lower()
            self.control_mode = req.control_mode.lower()
            self.speed_multiplier = float(req.speed_multiplier)
            self.use_gui = bool(req.use_gui)
            self.error_message = None
            self.real_elapsed_seconds = 0.0
            self._manual_target_group = None
            self.chart_history.clear()
            self.collector.reset()

            # Ensure network & routes exist
            net_path = build_four_way_network(force=False)
            _, sumocfg_path, planned_count = generate_routes_for_scenario(cfg, net_file_path=net_path)

            self.session_id = f"SIM-{uuid.uuid4().hex[:8].upper()}"
            self._traci_label = f"stms_{self.session_id}"
            self.started_at_iso = datetime.now(timezone.utc).isoformat()

            # Initialize controllers
            timings = cfg.signal_timings
            self.state_machine = SignalStateMachine(
                tls_id="J0",
                min_green=timings.min_green,
                max_green=timings.max_green,
                yellow_time=timings.yellow_time,
                all_red_time=timings.all_red_time,
            )
            self.fixed_controller = FixedTimeController(
                ns_green=timings.fixed_ns_green,
                ew_green=timings.fixed_ew_green,
            )
            self.adaptive_controller = SumoAdaptiveController(
                timings=timings,
                weights=cfg.adaptive_weights,
            )
            self.max_pressure_controller = MaxPressureController(timings=timings)
            self.active_incidents = []

            cmd = self.sumo_manager.build_command(
                sumocfg_path=sumocfg_path,
                use_gui=self.use_gui,
                step_length=1.0,
                seed=cfg.seed,
            )
            logger.info(f"[{self.session_id}] Starting SUMO ({'GUI' if self.use_gui else 'headless'}) with {planned_count} planned vehicles...")
            traci.start(cmd, label=self._traci_label)
            conn = traci.getConnection(self._traci_label)
            sim_time = conn.simulation.getTime()
            self.state_machine.initialize_from_traci(conn, sim_time)

            self.status = "RUNNING"
            self._last_wall_time = time.time()
            self._stop_event.clear()

            # Perform initial step at t=0 so snapshot is immediately populated
            self._step_once_locked(conn)

            self._thread = threading.Thread(target=self._run_loop, daemon=True, name=f"SUMO-{self.session_id}")
            self._thread.start()
            return self.get_status()

    def _step_once_locked(self, conn) -> bool:
        """Execute one SUMO step + AI/Fixed decision + TraCI signal update. Returns False if ended."""
        sim_time = conn.simulation.getTime()
        if sim_time >= self.scenario_config.duration_seconds:
            return False

        conn.simulationStep()
        sim_time = conn.simulation.getTime()
        obs = self.collector.collect(conn, sim_time)

        force_clearance = False
        if self.control_mode == "manual":
            active_grp = self.state_machine.active_group
            desired_grp = self._manual_target_group or active_grp
            desired_dur = float(self.scenario_config.signal_timings.max_green)
            if self._manual_target_group and self._manual_target_group != active_grp:
                force_clearance = True
                self._manual_target_group = None
            ai_meta = {
                "controller": "MANUAL_OVERRIDE",
                "selected_group": desired_grp,
                "allocated_green": desired_dur,
                "reason": f"Manual Control Active — Target Phase: {desired_grp}_GREEN (safe clearance enforced).",
                "demand_scores": {"NS": 0.0, "EW": 0.0},
                "emergency_active": False,
            }
        elif self.controller_type == "fixed":
            desired_grp, desired_dur, ai_meta = self.fixed_controller.decide(obs, self.state_machine, sim_time)
        elif self.controller_type == "max_pressure":
            desired_grp, desired_dur, ai_meta, force_clearance = self.max_pressure_controller.decide(
                obs, self.state_machine, sim_time
            )
        else:
            desired_grp, desired_dur, ai_meta, force_clearance = self.adaptive_controller.decide(
                obs, self.state_machine, sim_time
            )

        sig_status = self.state_machine.step(
            conn,
            sim_time,
            desired_group=desired_grp,
            desired_green_duration=desired_dur,
            force_clearance=force_clearance,
        )

        snap = {
            "session_id": self.session_id,
            "status": self.status,
            "connected": True,
            "sim_time": round(sim_time, 1),
            "real_elapsed_seconds": round(self.real_elapsed_seconds, 1),
            "speed_multiplier": self.speed_multiplier,
            "controller_type": self.controller_type,
            "control_mode": self.control_mode,
            "scenario": self.scenario_config.model_dump(),
            "approaches": obs["approaches"],
            "signals": sig_status,
            "ai_decision": ai_meta,
            "metrics": obs["metrics"],
            "vehicles": obs["vehicles"],
            "emergency_vehicle": obs["emergency_vehicle"],
            "active_incidents": list(self.active_incidents),
            "error": self.error_message,
        }
        self.latest_snapshot = snap

        self.chart_history.append({
            "sim_time": round(sim_time, 1),
            "north_count": obs["approaches"]["NORTH"]["vehicle_count"],
            "south_count": obs["approaches"]["SOUTH"]["vehicle_count"],
            "east_count": obs["approaches"]["EAST"]["vehicle_count"],
            "west_count": obs["approaches"]["WEST"]["vehicle_count"],
            "north_wait": obs["approaches"]["NORTH"]["average_waiting_time"],
            "south_wait": obs["approaches"]["SOUTH"]["average_waiting_time"],
            "east_wait": obs["approaches"]["EAST"]["average_waiting_time"],
            "west_wait": obs["approaches"]["WEST"]["average_waiting_time"],
            "north_queue": obs["approaches"]["NORTH"]["queue_length_m"],
            "south_queue": obs["approaches"]["SOUTH"]["queue_length_m"],
            "east_queue": obs["approaches"]["EAST"]["queue_length_m"],
            "west_queue": obs["approaches"]["WEST"]["queue_length_m"],
            "avg_speed_kmh": obs["metrics"]["average_speed_kmh"],
            "throughput_vph": obs["metrics"]["throughput_vph"],
            "congestion_pct": obs["metrics"]["congestion_percentage"],
            "active_vehicles": obs["metrics"]["total_vehicles_active"],
            "ns_demand": ai_meta.get("demand_scores", {}).get("NS", 0.0),
            "ew_demand": ai_meta.get("demand_scores", {}).get("EW", 0.0),
        })
        return True

    def _run_loop(self):
        while not self._stop_event.is_set():
            sleep_sec = 1.0
            with self._lock:
                if self.status != "RUNNING":
                    self._last_wall_time = time.time()
                else:
                    now = time.time()
                    if self._last_wall_time is not None:
                        self.real_elapsed_seconds += (now - self._last_wall_time)
                    self._last_wall_time = now
                    try:
                        conn = traci.getConnection(self._traci_label)
                        cont = self._step_once_locked(conn)
                        if not cont:
                            self.status = "COMPLETED"
                            self.latest_snapshot["status"] = "COMPLETED"
                            self.latest_snapshot["connected"] = False
                            self._save_session_record("COMPLETED")
                            self._close_traci()
                            break
                    except Exception as e:
                        logger.error(f"[{self.session_id}] Simulation loop error: {e}", exc_info=True)
                        self.status = "ERROR"
                        self.error_message = f"SUMO TraCI connection lost: {e}"
                        self.latest_snapshot["status"] = "ERROR"
                        self.latest_snapshot["connected"] = False
                        self.latest_snapshot["error"] = self.error_message
                        self._save_session_record("ERROR")
                        self._close_traci()
                        break

                sleep_sec = max(0.04, 1.0 / max(0.5, self.speed_multiplier))

            self._stop_event.wait(sleep_sec)

    def pause(self) -> Dict[str, Any]:
        with self._lock:
            if self.status == "RUNNING":
                self.status = "PAUSED"
                self.latest_snapshot["status"] = "PAUSED"
            return self.get_status()

    def resume(self) -> Dict[str, Any]:
        with self._lock:
            if self.status == "PAUSED":
                self._last_wall_time = time.time()
                self.status = "RUNNING"
                self.latest_snapshot["status"] = "RUNNING"
            return self.get_status()

    def stop(self) -> Dict[str, Any]:
        self._stop_event.set()
        if self._thread and self._thread.is_alive() and threading.current_thread() != self._thread:
            self._thread.join(timeout=3.0)
        with self._lock:
            if self.status in ("RUNNING", "PAUSED"):
                self.status = "STOPPED"
                self.latest_snapshot["status"] = "STOPPED"
                self.latest_snapshot["connected"] = False
                self._save_session_record("STOPPED")
            self._close_traci()
            return self.get_status()

    def reset(self) -> Dict[str, Any]:
        self.stop()
        with self._lock:
            self.session_id = None
            self.status = "IDLE"
            self.error_message = None
            self.real_elapsed_seconds = 0.0
            self.collector.reset()
            self.chart_history.clear()
            self.latest_snapshot = self._empty_snapshot()
            return self.get_status()

    def restart(self) -> Dict[str, Any]:
        req = SimulationStartRequest(
            scenario_id=self.scenario_config.id,
            controller_type=self.controller_type,
            control_mode=self.control_mode,
            use_gui=self.use_gui,
            speed_multiplier=self.speed_multiplier,
            custom_config=self.scenario_config,
        )
        return self.start(req)

    def step_forward(self, steps: int = 1) -> Dict[str, Any]:
        with self._lock:
            if self.status not in ("PAUSED", "RUNNING"):
                raise RuntimeError("Simulation must be active (RUNNING or PAUSED) to step forward.")
            conn = traci.getConnection(self._traci_label)
            for _ in range(max(1, min(60, int(steps)))):
                cont = self._step_once_locked(conn)
                if not cont:
                    self.status = "COMPLETED"
                    self.latest_snapshot["status"] = "COMPLETED"
                    self.latest_snapshot["connected"] = False
                    self._save_session_record("COMPLETED")
                    self._close_traci()
                    break
            return self.get_status()

    def set_speed(self, speed_multiplier: float) -> Dict[str, Any]:
        with self._lock:
            self.speed_multiplier = max(0.5, min(20.0, float(speed_multiplier)))
            self.latest_snapshot["speed_multiplier"] = self.speed_multiplier
            return self.get_status()

    def set_control_mode(self, mode: str, controller_type: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            m = mode.lower()
            if m not in ("automatic", "manual"):
                raise ValueError("control mode must be 'automatic' or 'manual'.")
            self.control_mode = m
            if controller_type:
                ct = controller_type.lower()
                if ct not in ("adaptive", "fixed", "max_pressure"):
                    raise ValueError("controller_type must be 'adaptive', 'max_pressure', or 'fixed'.")
                self.controller_type = ct
            self.latest_snapshot["control_mode"] = self.control_mode
            self.latest_snapshot["controller_type"] = self.controller_type
            return self.get_status()

    def manual_switch_phase(self, target_phase: str) -> Dict[str, Any]:
        with self._lock:
            tp = target_phase.upper().strip()
            phase_to_group = {
                "NS_GREEN": "NS",
                "EW_GREEN": "EW",
                "EAST_GREEN": "EAST",
                "WEST_GREEN": "WEST",
                "NORTH_GREEN": "NORTH",
                "SOUTH_GREEN": "SOUTH",
                "NS": "NS",
                "EW": "EW",
                "EAST": "EAST",
                "WEST": "WEST",
                "NORTH": "NORTH",
                "SOUTH": "SOUTH",
            }
            if tp not in phase_to_group:
                raise ValueError(
                    "target_phase must be 'EAST_GREEN', 'WEST_GREEN', 'NORTH_GREEN', 'SOUTH_GREEN', 'NS_GREEN', or 'EW_GREEN'."
                )
            if self.status not in ("RUNNING", "PAUSED"):
                raise RuntimeError("Simulation is not active.")
            self.control_mode = "manual"
            self._manual_target_group = phase_to_group[tp]
            self.latest_snapshot["control_mode"] = "manual"
            return self.get_status()

    def inject_emergency_vehicle(self, approach: str = "NORTH") -> Dict[str, Any]:
        with self._lock:
            if self.status not in ("RUNNING", "PAUSED"):
                raise RuntimeError("Simulation must be running or paused to inject an emergency vehicle.")
            app = approach.upper()
            if app not in APPROACH_ROUTES:
                raise ValueError("approach must be NORTH, SOUTH, EAST, or WEST.")
            conn = traci.getConnection(self._traci_label)
            route_id = APPROACH_ROUTES[app][0][0]
            vid = f"emg_live_{app[0]}_{int(conn.simulation.getTime())}_{uuid.uuid4().hex[:4]}"
            conn.vehicle.add(vid, route_id, typeID="emergency", depart="now", departLane="best", departSpeed="max")
            logger.info(f"[{self.session_id}] Injected live emergency vehicle {vid} on {app}")
            return {"injected": True, "vehicle_id": vid, "approach": app}

    def set_lane_incident(self, approach: str = "NORTH", lane_index: int = 1, active: bool = True) -> Dict[str, Any]:
        with self._lock:
            if self.status not in ("RUNNING", "PAUSED"):
                raise RuntimeError("Simulation must be running or paused to toggle a lane incident.")
            app = approach.upper()
            edge_map = {"NORTH": "N_in", "SOUTH": "S_in", "EAST": "E_in", "WEST": "W_in"}
            if app not in edge_map:
                raise ValueError("approach must be NORTH, SOUTH, EAST, or WEST.")
            lane_id = f"{edge_map[app]}_{int(lane_index)}"
            conn = traci.getConnection(self._traci_label)
            if active:
                conn.lane.setMaxSpeed(lane_id, 0.1)
                if not any(x["lane_id"] == lane_id for x in self.active_incidents):
                    self.active_incidents.append({"approach": app, "lane_id": lane_id, "sim_time": round(conn.simulation.getTime(), 1)})
            else:
                conn.lane.setMaxSpeed(lane_id, 13.89)
                self.active_incidents = [x for x in self.active_incidents if x["lane_id"] != lane_id]
            self.latest_snapshot["active_incidents"] = list(self.active_incidents)
            return {"lane_id": lane_id, "active": active, "active_incidents": list(self.active_incidents)}

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            snap = dict(self.latest_snapshot)
            snap["chart_history"] = list(self.chart_history)
            snap["environment"] = check_sumo_environment()
            return snap

    def run_comparison(self, req: ComparisonRequest) -> Dict[str, Any]:
        """
        Run Fixed-Time vs Adaptive AI headlessly with the exact same scenario & seed,
        and compute real performance improvements.
        """
        cfg = req.custom_config or self.scenario_service.get_scenario(req.scenario_id)
        if not cfg:
            raise ValueError(f"Scenario '{req.scenario_id}' not found.")
        cfg.duration_seconds = req.duration_seconds
        cfg.seed = req.seed

        net_path = build_four_way_network(force=False)
        rou_path = os.path.join(DATA_DIR, f"cmp_{uuid.uuid4().hex[:6]}.rou.xml")
        cfg_path = os.path.join(DATA_DIR, f"cmp_{uuid.uuid4().hex[:6]}.sumocfg")
        generate_routes_for_scenario(cfg, output_rou_path=rou_path, output_cfg_path=cfg_path, net_file_path=net_path)

        try:
            fixed_res = self._run_headless_benchmark(cfg, cfg_path, "fixed")
            adaptive_res = self._run_headless_benchmark(cfg, cfg_path, "adaptive")
            max_p_res = self._run_headless_benchmark(cfg, cfg_path, "max_pressure")
        finally:
            for p in (rou_path, cfg_path):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass

        def pct_improve_lower_better(baseline: float, adaptive: float) -> float:
            if baseline <= 0:
                return 0.0
            return round(((baseline - adaptive) / baseline) * 100.0, 2)

        def pct_improve_higher_better(baseline: float, adaptive: float) -> float:
            if baseline <= 0:
                return 0.0
            return round(((adaptive - baseline) / baseline) * 100.0, 2)

        improvements = {
            "average_waiting_time_pct": pct_improve_lower_better(fixed_res["average_waiting_time"], adaptive_res["average_waiting_time"]),
            "total_waiting_time_pct": pct_improve_lower_better(fixed_res["total_waiting_time"], adaptive_res["total_waiting_time"]),
            "average_queue_length_pct": pct_improve_lower_better(fixed_res["average_queue_length_m"], adaptive_res["average_queue_length_m"]),
            "max_queue_length_pct": pct_improve_lower_better(fixed_res["max_queue_length_m"], adaptive_res["max_queue_length_m"]),
            "total_stops_pct": pct_improve_lower_better(fixed_res["total_stops"], adaptive_res["total_stops"]),
            "congestion_duration_pct": pct_improve_lower_better(fixed_res["congestion_duration_seconds"], adaptive_res["congestion_duration_seconds"]),
            "throughput_pct": pct_improve_higher_better(fixed_res["throughput_vph"], adaptive_res["throughput_vph"]),
            "average_speed_pct": pct_improve_higher_better(fixed_res["average_speed_kmh"], adaptive_res["average_speed_kmh"]),
            "vehicles_completed_pct": pct_improve_higher_better(fixed_res["total_vehicles_completed"], adaptive_res["total_vehicles_completed"]),
            "co2_reduction_pct": pct_improve_lower_better(fixed_res.get("total_co2_g", 0.0), adaptive_res.get("total_co2_g", 0.0)),
            "fuel_reduction_pct": pct_improve_lower_better(fixed_res.get("total_fuel_ml", 0.0), adaptive_res.get("total_fuel_ml", 0.0)),
        }

        return {
            "scenario_id": cfg.id,
            "scenario_name": cfg.name,
            "duration_seconds": cfg.duration_seconds,
            "seed": cfg.seed,
            "fixed_time": fixed_res,
            "adaptive_ai": adaptive_res,
            "max_pressure": max_p_res,
            "improvements": improvements,
        }

    def _run_headless_benchmark(self, cfg: ScenarioConfig, sumocfg_path: str, ctrl_type: str) -> Dict[str, Any]:
        label = f"cmp_{ctrl_type}_{uuid.uuid4().hex[:6]}"
        mgr = SUMOManager()
        cmd = mgr.build_command(sumocfg_path=sumocfg_path, use_gui=False, step_length=1.0, seed=cfg.seed)
        collector = TraCITelemetryCollector()
        timings = cfg.signal_timings
        sm = SignalStateMachine(
            tls_id="J0",
            min_green=timings.min_green,
            max_green=timings.max_green,
            yellow_time=timings.yellow_time,
            all_red_time=timings.all_red_time,
        )
        fixed_ctrl = FixedTimeController(ns_green=timings.fixed_ns_green, ew_green=timings.fixed_ew_green)
        adaptive_ctrl = SumoAdaptiveController(timings=timings, weights=cfg.adaptive_weights)
        mp_ctrl = MaxPressureController(timings=timings)

        traci.start(cmd, label=label)
        try:
            conn = traci.getConnection(label)
            sm.initialize_from_traci(conn, conn.simulation.getTime())
            for _ in range(cfg.duration_seconds):
                conn.simulationStep()
                t = conn.simulation.getTime()
                obs = collector.collect(conn, t)
                if ctrl_type == "fixed":
                    grp, dur, _ = fixed_ctrl.decide(obs, sm, t)
                    force = False
                elif ctrl_type == "max_pressure":
                    grp, dur, _, force = mp_ctrl.decide(obs, sm, t)
                else:
                    grp, dur, _, force = adaptive_ctrl.decide(obs, sm, t)
                sm.step(conn, t, desired_group=grp, desired_green_duration=dur, force_clearance=force)
            report = collector.get_summary_report(conn.simulation.getTime())
            sig = sm.get_status(conn.simulation.getTime())
            report["total_signal_changes"] = sig["total_signal_changes"]
            report["average_green_duration"] = sig["average_green_duration"]
            return report
        finally:
            try:
                traci.getConnection(label).close()
            except Exception:
                pass
            mgr.cleanup()


# Global singleton
simulation_runner = SimulationRunner()
