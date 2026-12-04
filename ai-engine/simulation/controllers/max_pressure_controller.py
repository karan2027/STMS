"""
Max-Pressure (Backpressure) Adaptive Traffic Signal Controller for SUMO Digital Twin.
Computes phase pressure from incoming queue + waiting load vs competing phase
and switches phases to maximize intersection throughput while obeying safety constraints.
"""

from typing import Dict, Any, Tuple, Optional
from simulation.models.simulation_models import SignalTimingsConfig
from simulation.controllers.signal_state_machine import SignalStateMachine


class MaxPressureController:
    """
    Throughput-optimal Max-Pressure signal controller with anti-starvation and emergency priority.
    """

    def __init__(self, timings: Optional[SignalTimingsConfig] = None):
        self.timings = timings or SignalTimingsConfig()

    def decide(
        self,
        observation: Dict[str, Any],
        state_machine: SignalStateMachine,
        sim_time: float,
    ) -> Tuple[str, float, Dict[str, Any], bool]:
        approaches = observation.get("approaches", {})
        em_info = observation.get("emergency_vehicle")

        if em_info:
            em_app = str(em_info.get("approach", "NORTH")).upper()
            em_group = "NS" if em_app in ("NORTH", "SOUTH") else "EW"
            return em_group, float(self.timings.max_green), {
                "controller": "MAX_PRESSURE",
                "selected_group": em_group,
                "allocated_green": float(self.timings.max_green),
                "reason": f"MAX-PRESSURE EMERGENCY OVERRIDE: {em_app} ({em_info.get('id')})",
                "demand_scores": {"NS": 1.0 if em_group == "NS" else 0.0, "EW": 1.0 if em_group == "EW" else 0.0},
                "emergency_active": True,
                "emergency_vehicle": em_info,
            }, True

        def group_pressure(apps):
            q = sum(float(approaches.get(a, {}).get("waiting_count", 0)) for a in apps)
            v = sum(float(approaches.get(a, {}).get("vehicle_count", 0)) for a in apps)
            w = sum(float(approaches.get(a, {}).get("average_waiting_time", 0.0)) for a in apps)
            return round(q * 1.5 + v * 0.6 + w * 0.15, 2)

        ns_p = group_pressure(["NORTH", "SOUTH"])
        ew_p = group_pressure(["EAST", "WEST"])
        total_p = max(1.0, ns_p + ew_p)
        ns_norm = round(min(1.0, ns_p / 40.0), 3)
        ew_norm = round(min(1.0, ew_p / 40.0), 3)

        current_group = state_machine.active_group
        other_group = "EW" if current_group == "NS" else "NS"
        elapsed = sim_time - state_machine.phase_start_sim_time

        other_wait_time = sim_time - state_machine.last_green_end_time.get(other_group, sim_time)
        other_q = sum(
            int(approaches.get(a, {}).get("waiting_count", 0))
            for a in (["EAST", "WEST"] if other_group == "EW" else ["NORTH", "SOUTH"])
        )

        if other_q > 0 and other_wait_time >= self.timings.max_red_wait and elapsed >= self.timings.min_green:
            dur = float(self.timings.min_green + 10)
            return other_group, dur, {
                "controller": "MAX_PRESSURE",
                "selected_group": other_group,
                "allocated_green": dur,
                "reason": f"Max-Pressure Anti-Starvation: {other_group} waited {other_wait_time:.0f}s.",
                "demand_scores": {"NS": ns_norm, "EW": ew_norm},
                "emergency_active": False,
            }, True

        if ns_p > ew_p * 1.05:
            selected = "NS"
            share = ns_p / total_p
        elif ew_p > ns_p * 1.05:
            selected = "EW"
            share = ew_p / total_p
        else:
            selected = other_group if elapsed >= state_machine.target_duration else current_group
            share = 0.5

        dur = round(
            max(self.timings.min_green, min(self.timings.max_green, self.timings.min_green + share * (self.timings.max_green - self.timings.min_green))),
            1,
        )
        cur_q = sum(
            int(approaches.get(a, {}).get("waiting_count", 0))
            for a in (["NORTH", "SOUTH"] if current_group == "NS" else ["EAST", "WEST"])
        )
        force_early = (selected != current_group and cur_q == 0 and elapsed >= self.timings.min_green)

        return selected, dur, {
            "controller": "MAX_PRESSURE",
            "selected_group": selected,
            "allocated_green": dur,
            "reason": f"Max-Pressure: NS_P={ns_p}, EW_P={ew_p} -> {selected} ({dur}s).",
            "demand_scores": {"NS": ns_norm, "EW": ew_norm},
            "emergency_active": False,
        }, force_early
