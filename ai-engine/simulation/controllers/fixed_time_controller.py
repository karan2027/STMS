"""
Traditional Fixed-Time Traffic Signal Controller (Baseline Controller A).
Alternates NS_GREEN and EW_GREEN using fixed configured durations.
"""

from typing import Dict, Any, Tuple
from simulation.controllers.signal_state_machine import SignalStateMachine


class FixedTimeController:
    def __init__(self, ns_green: int = 25, ew_green: int = 25):
        self.ns_green = max(5, int(ns_green))
        self.ew_green = max(5, int(ew_green))

    def decide(self, observation: Dict[str, Any], state_machine: SignalStateMachine, sim_time: float) -> Tuple[str, float, Dict[str, Any]]:
        current = state_machine.current_state
        elapsed = sim_time - state_machine.phase_start_sim_time

        if current == "NS_GREEN":
            if elapsed >= self.ns_green:
                desired_group = "EW"
                desired_dur = float(self.ew_green)
            else:
                desired_group = "NS"
                desired_dur = float(self.ns_green)
        elif current == "EW_GREEN":
            if elapsed >= self.ew_green:
                desired_group = "NS"
                desired_dur = float(self.ns_green)
            else:
                desired_group = "EW"
                desired_dur = float(self.ew_green)
        else:
            desired_group = "EW" if "EW" in current else "NS"
            desired_dur = float(self.ew_green if desired_group == "EW" else self.ns_green)

        meta = {
            "controller": "FIXED_TIME",
            "selected_group": desired_group,
            "allocated_green": desired_dur,
            "reason": f"Fixed-Time Schedule: NS={self.ns_green}s, EW={self.ew_green}s",
            "demand_scores": {"NS": 0.0, "EW": 0.0},
            "emergency_active": False,
        }
        return desired_group, desired_dur, meta
