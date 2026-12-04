"""
Safe SUMO Traffic Light Phase-Transition State Machine.
Maps SUMO controlled links dynamically, enforces yellow & all-red clearance,
prevents conflicting simultaneous greens, and uses simulation time (not wall-clock).
"""

import logging
from typing import Dict, List, Optional, Tuple, Any

logger = logging.getLogger("SignalStateMachine")


class SignalStateMachine:
    """
    Authoritative TraCI traffic light state machine for 4-way junction (J0).
    """

    def __init__(
        self,
        tls_id: str = "J0",
        min_green: int = 10,
        max_green: int = 45,
        yellow_time: int = 3,
        all_red_time: int = 1,
    ):
        self.tls_id = tls_id
        self.min_green = max(5, int(min_green))
        self.max_green = max(self.min_green, int(max_green))
        self.yellow_time = max(2, int(yellow_time))
        self.all_red_time = max(0, int(all_red_time))

        # Dynamic link mapping discovered from SUMO
        self.num_links: int = 0
        self.index_to_approach: Dict[int, str] = {}
        self.index_to_is_left: Dict[int, bool] = {}

        # State machine variables (all times in SUMO simulation seconds)
        self.current_state: str = "NS_GREEN"  # NS_GREEN, NS_YELLOW, ALL_RED_TO_EW, EW_GREEN, EW_YELLOW, ALL_RED_TO_NS
        self.active_group: str = "NS"  # "NS" or "EW"
        self.pending_target_group: Optional[str] = None
        self.phase_start_sim_time: float = 0.0
        self.target_duration: float = float(self.min_green)
        self.last_green_end_time: Dict[str, float] = {"NS": 0.0, "EW": 0.0}

        # Telemetry & audit counters
        self.total_signal_changes: int = 0
        self.green_durations_history: List[Dict[str, Any]] = []
        self.actual_ryg_state: str = ""
        self.last_change_sim_time: float = 0.0

    def initialize_from_traci(self, traci_conn, sim_time: float = 0.0):
        """Inspect SUMO controlled links and bind exact character indices to approaches."""
        tls_list = traci_conn.trafficlight.getIDList()
        if self.tls_id not in tls_list:
            if not tls_list:
                raise RuntimeError("No traffic lights found in SUMO network.")
            self.tls_id = tls_list[0]

        controlled_links = traci_conn.trafficlight.getControlledLinks(self.tls_id)
        self.num_links = len(controlled_links)
        self.index_to_approach = {}
        self.index_to_is_left = {}

        for idx, link_group in enumerate(controlled_links):
            if not link_group:
                continue
            in_lane, out_lane, _ = link_group[0]
            app = self._lane_to_approach(in_lane)
            self.index_to_approach[idx] = app
            # Lane _2 is dedicated left-turn in our 3-lane network
            self.index_to_is_left[idx] = in_lane.endswith("_2")

        self.phase_start_sim_time = sim_time
        self.last_change_sim_time = sim_time
        self.last_green_end_time = {"NS": sim_time, "EW": sim_time}
        self.current_state = "NS_GREEN"
        self.active_group = "NS"
        self.target_duration = float(self.min_green)
        self.apply_current_state(traci_conn, sim_time)
        logger.info(
            f"Initialized SignalStateMachine on TLS '{self.tls_id}' with {self.num_links} links. "
            f"Initial RYG: {self.actual_ryg_state}"
        )

    @staticmethod
    def _lane_to_approach(lane_id: str) -> str:
        lid = lane_id.upper()
        if lid.startswith("N_IN"):
            return "NORTH"
        if lid.startswith("S_IN"):
            return "SOUTH"
        if lid.startswith("E_IN"):
            return "EAST"
        if lid.startswith("W_IN"):
            return "WEST"
        return "UNKNOWN"

    def build_ryg_string(self, state_name: str) -> str:
        """Construct a valid SUMO RYG string for the given state_name."""
        chars: List[str] = []
        for idx in range(self.num_links):
            app = self.index_to_approach.get(idx, "UNKNOWN")
            is_left = self.index_to_is_left.get(idx, False)
            if state_name == "NS_GREEN":
                if app in ("NORTH", "SOUTH"):
                    chars.append("g" if is_left else "G")
                else:
                    chars.append("r")
            elif state_name == "NS_YELLOW":
                chars.append("y" if app in ("NORTH", "SOUTH") else "r")
            elif state_name == "EW_GREEN":
                if app in ("EAST", "WEST"):
                    chars.append("g" if is_left else "G")
                else:
                    chars.append("r")
            elif state_name == "EW_YELLOW":
                chars.append("y" if app in ("EAST", "WEST") else "r")
            else:  # ALL_RED_TO_EW, ALL_RED_TO_NS
                chars.append("r")

        ryg = "".join(chars)
        self.verify_no_conflicting_greens(ryg)
        return ryg

    def verify_no_conflicting_greens(self, ryg: str):
        """Safety invariant: NS and EW must NEVER be simultaneously green or yellow."""
        ns_active = any(
            ryg[i] in ("G", "g", "y", "Y")
            for i in range(len(ryg))
            if self.index_to_approach.get(i) in ("NORTH", "SOUTH")
        )
        ew_active = any(
            ryg[i] in ("G", "g", "y", "Y")
            for i in range(len(ryg))
            if self.index_to_approach.get(i) in ("EAST", "WEST")
        )
        if ns_active and ew_active:
            raise RuntimeError(f"SAFETY VIOLATION: Conflicting simultaneous NS and EW signal in '{ryg}'!")

    def apply_current_state(self, traci_conn, sim_time: float):
        """Send the RYG string to SUMO via TraCI and read back actual SUMO state."""
        ryg = self.build_ryg_string(self.current_state)
        traci_conn.trafficlight.setRedYellowGreenState(self.tls_id, ryg)
        self.actual_ryg_state = traci_conn.trafficlight.getRedYellowGreenState(self.tls_id)

    def request_phase_switch(
        self,
        target_group: str,
        next_green_duration: float,
        sim_time: float,
        force_immediate_clearance: bool = False,
    ) -> bool:
        """
        Request a transition to target_group ('NS' or 'EW').
        Obeys min_green unless force_immediate_clearance=True (used for emergency priority).
        """
        target_group = target_group.upper()
        if target_group not in ("NS", "EW"):
            raise ValueError(f"Invalid target_group '{target_group}'. Must be 'NS' or 'EW'.")

        elapsed = sim_time - self.phase_start_sim_time

        if self.current_state in ("NS_GREEN", "EW_GREEN"):
            current_group = "NS" if self.current_state == "NS_GREEN" else "EW"
            if target_group == current_group:
                # Extend green up to max_green
                self.target_duration = min(float(self.max_green), max(float(self.min_green), float(next_green_duration)))
                return False

            if not force_immediate_clearance and elapsed < self.min_green:
                return False

            # Begin safe yellow clearance
            self.pending_target_group = target_group
            self._next_green_duration_after_clearance = min(
                float(self.max_green), max(float(self.min_green), float(next_green_duration))
            )
            self.green_durations_history.append({
                "group": current_group,
                "duration": round(elapsed, 1),
                "sim_time": round(sim_time, 1),
            })
            if len(self.green_durations_history) > 200:
                self.green_durations_history = self.green_durations_history[-200:]

            self.last_green_end_time[current_group] = sim_time
            self.current_state = "NS_YELLOW" if current_group == "NS" else "EW_YELLOW"
            self.phase_start_sim_time = sim_time
            self.target_duration = float(self.yellow_time)
            self.last_change_sim_time = sim_time
            self.total_signal_changes += 1
            return True
        return False

    def step(
        self,
        traci_conn,
        sim_time: float,
        desired_group: Optional[str] = None,
        desired_green_duration: Optional[float] = None,
        force_clearance: bool = False,
    ) -> Dict[str, Any]:
        """
        Advance the signal state machine by one simulation step.
        Returns full signal status reflecting actual SUMO state.
        """
        elapsed = sim_time - self.phase_start_sim_time

        if self.current_state == "NS_YELLOW" and elapsed >= self.yellow_time:
            if self.all_red_time > 0:
                self.current_state = "ALL_RED_TO_EW"
                self.phase_start_sim_time = sim_time
                self.target_duration = float(self.all_red_time)
            else:
                self.current_state = "EW_GREEN"
                self.active_group = "EW"
                self.phase_start_sim_time = sim_time
                self.target_duration = getattr(self, "_next_green_duration_after_clearance", float(self.min_green))
            self.last_change_sim_time = sim_time
            self.total_signal_changes += 1

        elif self.current_state == "EW_YELLOW" and elapsed >= self.yellow_time:
            if self.all_red_time > 0:
                self.current_state = "ALL_RED_TO_NS"
                self.phase_start_sim_time = sim_time
                self.target_duration = float(self.all_red_time)
            else:
                self.current_state = "NS_GREEN"
                self.active_group = "NS"
                self.phase_start_sim_time = sim_time
                self.target_duration = getattr(self, "_next_green_duration_after_clearance", float(self.min_green))
            self.last_change_sim_time = sim_time
            self.total_signal_changes += 1

        elif self.current_state == "ALL_RED_TO_EW" and elapsed >= self.all_red_time:
            self.current_state = "EW_GREEN"
            self.active_group = "EW"
            self.phase_start_sim_time = sim_time
            self.target_duration = getattr(self, "_next_green_duration_after_clearance", float(self.min_green))
            self.last_change_sim_time = sim_time
            self.total_signal_changes += 1

        elif self.current_state == "ALL_RED_TO_NS" and elapsed >= self.all_red_time:
            self.current_state = "NS_GREEN"
            self.active_group = "NS"
            self.phase_start_sim_time = sim_time
            self.target_duration = getattr(self, "_next_green_duration_after_clearance", float(self.min_green))
            self.last_change_sim_time = sim_time
            self.total_signal_changes += 1

        elif self.current_state in ("NS_GREEN", "EW_GREEN"):
            current_group = "NS" if self.current_state == "NS_GREEN" else "EW"
            other_group = "EW" if current_group == "NS" else "NS"

            # Force switch if max_green exceeded
            if elapsed >= self.max_green:
                self.request_phase_switch(
                    other_group,
                    desired_green_duration or self.min_green,
                    sim_time,
                    force_immediate_clearance=True,
                )
            elif desired_group and desired_group != current_group:
                if force_clearance or elapsed >= self.target_duration or elapsed >= self.min_green:
                    # Only switch early if target_duration reached or forced
                    if force_clearance or elapsed >= self.target_duration:
                        self.request_phase_switch(
                            desired_group,
                            desired_green_duration or self.min_green,
                            sim_time,
                            force_immediate_clearance=force_clearance,
                        )

        self.apply_current_state(traci_conn, sim_time)
        return self.get_status(sim_time)

    def get_status(self, sim_time: float) -> Dict[str, Any]:
        elapsed = max(0.0, sim_time - self.phase_start_sim_time)
        remaining = max(0.0, self.target_duration - elapsed)

        ns_state = "RED"
        ew_state = "RED"
        if self.current_state == "NS_GREEN":
            ns_state = "GREEN"
        elif self.current_state == "NS_YELLOW":
            ns_state = "YELLOW"
        elif self.current_state == "EW_GREEN":
            ew_state = "GREEN"
        elif self.current_state == "EW_YELLOW":
            ew_state = "YELLOW"

        avg_green = 0.0
        if self.green_durations_history:
            avg_green = round(
                sum(x["duration"] for x in self.green_durations_history) / len(self.green_durations_history), 1
            )

        return {
            "tls_id": self.tls_id,
            "current_phase": self.current_state,
            "active_group": self.active_group,
            "ns_signal": ns_state,
            "ew_signal": ew_state,
            "approaches": {
                "NORTH": ns_state,
                "SOUTH": ns_state,
                "EAST": ew_state,
                "WEST": ew_state,
            },
            "remaining_seconds": round(remaining, 1),
            "elapsed_seconds": round(elapsed, 1),
            "target_duration": round(self.target_duration, 1),
            "actual_ryg_state": self.actual_ryg_state,
            "last_change_sim_time": round(self.last_change_sim_time, 1),
            "total_signal_changes": self.total_signal_changes,
            "average_green_duration": avg_green,
            "next_expected_phase": (
                "EW_GREEN" if self.current_state in ("NS_GREEN", "NS_YELLOW", "ALL_RED_TO_EW") else "NS_GREEN"
            ),
        }
