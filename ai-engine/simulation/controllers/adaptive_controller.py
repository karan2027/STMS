"""
AI-Based Adaptive Traffic Signal Controller (Controller B) for SUMO Digital Twin.
Connects SUMO TraCI observations to STMS's existing AdaptiveSignalController & Webster logic,
combined with configurable multi-factor Demand Scoring, Anti-Starvation, and Emergency Priority.
"""

from typing import Dict, Any, Tuple, Optional
from simulation.models.simulation_models import AdaptiveWeights, SignalTimingsConfig
from simulation.controllers.signal_state_machine import SignalStateMachine


class SumoAdaptiveController:
    """
    SUMO Adaptive Signal Controller using Webster green split allocation,
    simulation-time demand scoring, anti-starvation, and emergency priority.
    """

    def __init__(
        self,
        timings: Optional[SignalTimingsConfig] = None,
        weights: Optional[AdaptiveWeights] = None,
    ):
        self.timings = timings or SignalTimingsConfig()
        self.weights = weights or AdaptiveWeights()
        self.emergency_events: list = []

    def _calculate_webster_allocations(self, tele: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Compute Webster-style NS / EW green splits bounded by [min_green, max_green]."""
        sat_flow = 1800.0
        ns_y = max(
            float(tele.get("NORTH", {}).get("flowRateVph", 0.0)) / sat_flow,
            float(tele.get("SOUTH", {}).get("flowRateVph", 0.0)) / sat_flow,
            float(tele.get("NORTH", {}).get("queueCount", 0)) * 0.03,
            float(tele.get("SOUTH", {}).get("queueCount", 0)) * 0.03,
            0.05,
        )
        ew_y = max(
            float(tele.get("EAST", {}).get("flowRateVph", 0.0)) / sat_flow,
            float(tele.get("WEST", {}).get("flowRateVph", 0.0)) / sat_flow,
            float(tele.get("EAST", {}).get("queueCount", 0)) * 0.03,
            float(tele.get("WEST", {}).get("queueCount", 0)) * 0.03,
            0.05,
        )
        y_sum = min(0.85, ns_y + ew_y)
        lost_time = 2.0 * (self.timings.yellow_time + self.timings.all_red_time + 2.0)
        opt_cycle = max(
            2.0 * self.timings.min_green + lost_time,
            min(2.0 * self.timings.max_green + lost_time, (1.5 * lost_time + 5.0) / max(0.15, 1.0 - y_sum)),
        )
        avail_green = max(2.0 * self.timings.min_green, opt_cycle - lost_time)
        ns_green = max(self.timings.min_green, min(self.timings.max_green, round(avail_green * (ns_y / (ns_y + ew_y)))))
        ew_green = max(self.timings.min_green, min(self.timings.max_green, round(avail_green * (ew_y / (ns_y + ew_y)))))
        return {"phaseGreenSeconds": [ns_green, ew_green]}

    def _score_approach(self, app_data: Dict[str, Any]) -> float:
        """
        Compute normalized Demand Score in [0, 1] for one approach:
        Demand = W1*NormQueue + W2*NormCount + W3*NormWait + W4*NormCongestion + W5*NormArrival
        """
        norm_queue = min(1.0, float(app_data.get("queue_length_m", 0.0)) / 120.0)
        norm_count = min(1.0, float(app_data.get("vehicle_count", 0)) / 25.0)
        norm_wait = min(1.0, float(app_data.get("average_waiting_time", 0.0)) / 60.0)

        cong_map = {"LOW": 0.15, "MODERATE": 0.45, "HIGH": 0.75, "SEVERE": 1.0}
        norm_cong = cong_map.get(str(app_data.get("congestion_level", "LOW")).upper(), 0.15)
        norm_arrival = min(1.0, float(app_data.get("arrival_rate_vph", 0.0)) / 1500.0)

        w = self.weights
        w_sum = (w.w_queue + w.w_vehicle_count + w.w_waiting_time + w.w_congestion + w.w_arrival_rate) or 1.0
        score = (
            w.w_queue * norm_queue
            + w.w_vehicle_count * norm_count
            + w.w_waiting_time * norm_wait
            + w.w_congestion * norm_cong
            + w.w_arrival_rate * norm_arrival
        ) / w_sum
        return round(score, 4)

    def _to_stms_telemetry(self, approaches: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Adapter converting SUMO TrafficObservation into STMS AdaptiveSignalController telemetry format."""
        tele: Dict[str, Dict[str, Any]] = {}
        for d in ["NORTH", "SOUTH", "EAST", "WEST"]:
            a = approaches.get(d, {})
            tele[d] = {
                "streamStatus": "LIVE",
                "queueCount": int(a.get("waiting_count", 0)),
                "activeVehicles": int(a.get("vehicle_count", 0)),
                "flowRateVph": float(a.get("arrival_rate_vph", 0.0)),
                "averageSpeedKmh": float(a.get("average_speed_kmh", 0.0)),
                "hasEmergencyVehicle": bool(a.get("has_emergency", False)),
            }
        return tele

    def decide(
        self,
        observation: Dict[str, Any],
        state_machine: SignalStateMachine,
        sim_time: float,
    ) -> Tuple[str, float, Dict[str, Any], bool]:
        """
        Evaluate SUMO observation and return:
        (desired_group, desired_green_duration, explanation_meta, force_clearance)
        """
        approaches = observation.get("approaches", {})
        tele = self._to_stms_telemetry(approaches)
        webster = self._calculate_webster_allocations(tele)
        phase_greens = webster.get("phaseGreenSeconds", [self.timings.min_green, self.timings.min_green])
        ns_webster_green = float(phase_greens[0]) if len(phase_greens) > 0 else float(self.timings.min_green)
        ew_webster_green = float(phase_greens[1]) if len(phase_greens) > 1 else float(self.timings.min_green)

        # Calculate Demand Scores per approach and per group
        app_scores = {d: self._score_approach(approaches.get(d, {})) for d in ["NORTH", "SOUTH", "EAST", "WEST"]}
        ns_demand = round((app_scores["NORTH"] + app_scores["SOUTH"]) / 2.0, 4)
        ew_demand = round((app_scores["EAST"] + app_scores["WEST"]) / 2.0, 4)

        ns_wait_count = approaches.get("NORTH", {}).get("waiting_count", 0) + approaches.get("SOUTH", {}).get("waiting_count", 0)
        ew_wait_count = approaches.get("EAST", {}).get("waiting_count", 0) + approaches.get("WEST", {}).get("waiting_count", 0)

        # 1. Check Emergency Vehicle Priority
        em_info = observation.get("emergency_vehicle")
        if em_info:
            em_app = str(em_info.get("approach", "NORTH")).upper()
            em_group = "NS" if em_app in ("NORTH", "SOUTH") else "EW"
            reason = (
                f"EMERGENCY PRIORITY: {em_info.get('type', 'ambulance').upper()} ({em_info.get('id')}) "
                f"approaching from {em_app} ({em_info.get('distance_m', 0):.1f}m away). Granting {em_group} safe green."
            )
            return em_group, float(self.timings.max_green), {
                "controller": "ADAPTIVE_AI",
                "selected_group": em_group,
                "allocated_green": float(self.timings.max_green),
                "reason": reason,
                "demand_scores": {"NS": ns_demand, "EW": ew_demand},
                "approach_scores": app_scores,
                "webster_cycle": webster.get("optimalCycleSeconds", 60),
                "emergency_active": True,
                "emergency_vehicle": em_info,
            }, True

        current_group = state_machine.active_group
        elapsed = sim_time - state_machine.phase_start_sim_time

        # 2. Anti-starvation check
        other_group = "EW" if current_group == "NS" else "NS"
        other_wait_time = sim_time - state_machine.last_green_end_time.get(other_group, sim_time)
        other_has_waiting = (ew_wait_count > 0) if other_group == "EW" else (ns_wait_count > 0)

        if other_has_waiting and other_wait_time >= self.timings.max_red_wait and elapsed >= self.timings.min_green:
            dur = ew_webster_green if other_group == "EW" else ns_webster_green
            reason = (
                f"Anti-Starvation: {other_group} waited {other_wait_time:.0f}s "
                f"(>= {self.timings.max_red_wait}s limit) with {ew_wait_count if other_group == 'EW' else ns_wait_count} waiting vehicles."
            )
            return other_group, dur, {
                "controller": "ADAPTIVE_AI",
                "selected_group": other_group,
                "allocated_green": dur,
                "reason": reason,
                "demand_scores": {"NS": ns_demand, "EW": ew_demand},
                "approach_scores": app_scores,
                "webster_cycle": webster.get("optimalCycleSeconds", 60),
                "emergency_active": False,
            }, True

        # 3. Demand-driven adaptive selection
        # Compute adaptive green duration from demand + Webster
        ns_adaptive_green = round(
            max(self.timings.min_green, min(self.timings.max_green, max(ns_webster_green, self.timings.min_green + ns_demand * (self.timings.max_green - self.timings.min_green)))),
            1,
        )
        ew_adaptive_green = round(
            max(self.timings.min_green, min(self.timings.max_green, max(ew_webster_green, self.timings.min_green + ew_demand * (self.timings.max_green - self.timings.min_green)))),
            1,
        )

        if ns_demand > ew_demand * 1.10 and ns_wait_count > 0:
            selected = "NS"
            dur = ns_adaptive_green
            force_early = (current_group == "EW" and ew_wait_count == 0 and elapsed >= self.timings.min_green)
            reason = (
                f"North-South selected (demand {ns_demand:.2f} vs EW {ew_demand:.2f}; "
                f"NS waiting={ns_wait_count}, EW waiting={ew_wait_count}). Adaptive green={dur}s."
            )
            return selected, dur, {
                "controller": "ADAPTIVE_AI",
                "selected_group": selected,
                "allocated_green": dur,
                "reason": reason,
                "demand_scores": {"NS": ns_demand, "EW": ew_demand},
                "approach_scores": app_scores,
                "webster_cycle": webster.get("optimalCycleSeconds", 60),
                "emergency_active": False,
            }, force_early
        elif ew_demand > ns_demand * 1.10 and ew_wait_count > 0:
            selected = "EW"
            dur = ew_adaptive_green
            force_early = (current_group == "NS" and ns_wait_count == 0 and elapsed >= self.timings.min_green)
            reason = (
                f"East-West selected (demand {ew_demand:.2f} vs NS {ns_demand:.2f}; "
                f"EW waiting={ew_wait_count}, NS waiting={ns_wait_count}). Adaptive green={dur}s."
            )
            return selected, dur, {
                "controller": "ADAPTIVE_AI",
                "selected_group": selected,
                "allocated_green": dur,
                "reason": reason,
                "demand_scores": {"NS": ns_demand, "EW": ew_demand},
                "approach_scores": app_scores,
                "webster_cycle": webster.get("optimalCycleSeconds", 60),
                "emergency_active": False,
            }, force_early
        else:
            # Balanced / low demand: alternate once current phase target_duration completes
            if elapsed >= state_machine.target_duration and (ew_wait_count > 0 or ns_wait_count > 0):
                selected = other_group
            else:
                selected = current_group
            dur = ns_adaptive_green if selected == "NS" else ew_adaptive_green
            reason = (
                f"Balanced adaptive control: {selected} active (NS={ns_demand:.2f}, EW={ew_demand:.2f}, "
                f"Webster cycle={webster.get('optimalCycleSeconds', 60)}s)."
            )

        return selected, dur, {
            "controller": "ADAPTIVE_AI",
            "selected_group": selected,
            "allocated_green": dur,
            "reason": reason,
            "demand_scores": {"NS": ns_demand, "EW": ew_demand},
            "approach_scores": app_scores,
            "webster_cycle": webster.get("optimalCycleSeconds", 60),
            "emergency_active": False,
        }, False
