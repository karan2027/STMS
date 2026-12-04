"""
Scenario & Persistent Configuration Management Service for SUMO Simulation.
Provides 9 built-in academic & traffic engineering scenarios plus CRUD for custom configs.
"""

import json
import os
import copy
from typing import Dict, List, Optional
from simulation.models.simulation_models import ScenarioConfig


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CUSTOM_CONFIGS_FILE = os.path.join(DATA_DIR, "saved_configs.json")


BUILTIN_SCENARIOS: List[Dict] = [
    {
        "id": "balanced",
        "name": "Balanced Traffic",
        "description": "Equal traffic across all four approaches (~25% each) to verify adaptive fairness.",
        "traffic_volume": "medium",
        "arrival_rate_vph": 1200,
        "duration_seconds": 300,
        "distribution": {"north": 0.25, "south": 0.25, "east": 0.25, "west": 0.25},
        "vehicle_mix": {"car": 0.40, "motorcycle": 0.25, "auto_rickshaw": 0.15, "bus": 0.08, "truck": 0.10, "emergency": 0.02},
        "seed": 42
    },
    {
        "id": "north_south_heavy",
        "name": "North-South Heavy Traffic",
        "description": "Heavy arterial flow on North-South (76%) vs light East-West (24%).",
        "traffic_volume": "high",
        "arrival_rate_vph": 1600,
        "duration_seconds": 300,
        "distribution": {"north": 0.38, "south": 0.38, "east": 0.12, "west": 0.12},
        "vehicle_mix": {"car": 0.42, "motorcycle": 0.23, "auto_rickshaw": 0.15, "bus": 0.10, "truck": 0.08, "emergency": 0.02},
        "seed": 101
    },
    {
        "id": "east_west_heavy",
        "name": "East-West Heavy Traffic",
        "description": "Heavy cross-street demand on East-West (76%) vs light North-South (24%).",
        "traffic_volume": "high",
        "arrival_rate_vph": 1600,
        "duration_seconds": 300,
        "distribution": {"north": 0.12, "south": 0.12, "east": 0.38, "west": 0.38},
        "vehicle_mix": {"car": 0.42, "motorcycle": 0.23, "auto_rickshaw": 0.15, "bus": 0.10, "truck": 0.08, "emergency": 0.02},
        "seed": 102
    },
    {
        "id": "unequal",
        "name": "Unequal Directional Traffic",
        "description": "Asymmetric demand across all four approaches (40% N, 15% S, 30% E, 15% W).",
        "traffic_volume": "medium",
        "arrival_rate_vph": 1400,
        "duration_seconds": 300,
        "distribution": {"north": 0.40, "south": 0.15, "east": 0.30, "west": 0.15},
        "vehicle_mix": {"car": 0.38, "motorcycle": 0.27, "auto_rickshaw": 0.15, "bus": 0.08, "truck": 0.10, "emergency": 0.02},
        "seed": 103
    },
    {
        "id": "rush_hour",
        "name": "Rush Hour Congestion",
        "description": "Peak-hour high-density traffic (2400 vph) testing queue clearance and saturation.",
        "traffic_volume": "very_high",
        "arrival_rate_vph": 2400,
        "duration_seconds": 300,
        "distribution": {"north": 0.28, "south": 0.27, "east": 0.23, "west": 0.22},
        "vehicle_mix": {"car": 0.36, "motorcycle": 0.28, "auto_rickshaw": 0.18, "bus": 0.10, "truck": 0.06, "emergency": 0.02},
        "seed": 104
    },
    {
        "id": "sudden_surge",
        "name": "Sudden Traffic Surge",
        "description": "Normal baseline flow with a sudden 3x traffic surge on East approach (40s-130s).",
        "traffic_volume": "medium",
        "arrival_rate_vph": 1000,
        "duration_seconds": 240,
        "distribution": {"north": 0.25, "south": 0.25, "east": 0.25, "west": 0.25},
        "vehicle_mix": {"car": 0.40, "motorcycle": 0.25, "auto_rickshaw": 0.15, "bus": 0.08, "truck": 0.10, "emergency": 0.02},
        "surge_approach": "EAST",
        "surge_start_sec": 40,
        "surge_end_sec": 130,
        "surge_multiplier": 3.0,
        "seed": 105
    },
    {
        "id": "night_low",
        "name": "Low Traffic at Night",
        "description": "Sparse late-night traffic (300 vph) verifying minimal wasted green time.",
        "traffic_volume": "low",
        "arrival_rate_vph": 300,
        "duration_seconds": 240,
        "distribution": {"north": 0.25, "south": 0.25, "east": 0.25, "west": 0.25},
        "vehicle_mix": {"car": 0.45, "motorcycle": 0.15, "auto_rickshaw": 0.10, "bus": 0.05, "truck": 0.23, "emergency": 0.02},
        "seed": 106
    },
    {
        "id": "emergency_priority",
        "name": "Emergency Vehicle Priority",
        "description": "Medium traffic with scheduled Ambulance arrivals on East & North triggering safe priority.",
        "traffic_volume": "medium",
        "arrival_rate_vph": 1100,
        "duration_seconds": 240,
        "distribution": {"north": 0.25, "south": 0.25, "east": 0.25, "west": 0.25},
        "vehicle_mix": {"car": 0.42, "motorcycle": 0.25, "auto_rickshaw": 0.15, "bus": 0.08, "truck": 0.10, "emergency": 0.0},
        "emergency_spawn_times": [25, 95],
        "emergency_approach": "EAST",
        "seed": 107
    },
    {
        "id": "mixed_indian",
        "name": "Mixed Indian Urban Traffic",
        "description": "High proportion of two-wheelers (35%), auto-rickshaws (25%), buses, trucks, and cars.",
        "traffic_volume": "high",
        "arrival_rate_vph": 1800,
        "duration_seconds": 300,
        "distribution": {"north": 0.27, "south": 0.23, "east": 0.26, "west": 0.24},
        "vehicle_mix": {"car": 0.24, "motorcycle": 0.35, "auto_rickshaw": 0.25, "bus": 0.07, "truck": 0.07, "emergency": 0.02},
        "seed": 108
    }
]


class ScenarioService:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self._builtin_map: Dict[str, ScenarioConfig] = {
            s["id"]: ScenarioConfig(**s) for s in BUILTIN_SCENARIOS
        }
        self._custom_map: Dict[str, ScenarioConfig] = {}
        self._load_custom_configs()

    def _load_custom_configs(self):
        if os.path.exists(CUSTOM_CONFIGS_FILE):
            try:
                with open(CUSTOM_CONFIGS_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    for k, v in raw.items():
                        self._custom_map[k] = ScenarioConfig(**v)
            except Exception:
                self._custom_map = {}

    def _save_custom_configs(self):
        with open(CUSTOM_CONFIGS_FILE, "w", encoding="utf-8") as f:
            json.dump({k: v.model_dump() for k, v in self._custom_map.items()}, f, indent=2)

    def list_scenarios(self) -> List[Dict]:
        items = []
        for s in self._builtin_map.values():
            d = s.model_dump()
            d["builtin"] = True
            items.append(d)
        for s in self._custom_map.values():
            d = s.model_dump()
            d["builtin"] = False
            items.append(d)
        return items

    def get_scenario(self, scenario_id: str) -> Optional[ScenarioConfig]:
        if scenario_id in self._custom_map:
            return copy.deepcopy(self._custom_map[scenario_id])
        if scenario_id in self._builtin_map:
            return copy.deepcopy(self._builtin_map[scenario_id])
        return None

    def save_scenario(self, cfg: ScenarioConfig) -> Dict:
        if cfg.id in self._builtin_map:
            # Save as custom override or new ID
            cfg.id = f"{cfg.id}_custom"
        self._custom_map[cfg.id] = cfg
        self._save_custom_configs()
        d = cfg.model_dump()
        d["builtin"] = False
        return d

    def delete_scenario(self, scenario_id: str) -> bool:
        if scenario_id in self._builtin_map:
            raise ValueError("Cannot delete built-in scenario.")
        if scenario_id in self._custom_map:
            del self._custom_map[scenario_id]
            self._save_custom_configs()
            return True
        return False

    def duplicate_scenario(self, scenario_id: str, new_id: Optional[str] = None, new_name: Optional[str] = None) -> Dict:
        src = self.get_scenario(scenario_id)
        if not src:
            raise KeyError(f"Scenario '{scenario_id}' not found.")
        suffix = 1
        base_id = new_id or f"{src.id}_copy"
        candidate_id = base_id
        while candidate_id in self._builtin_map or candidate_id in self._custom_map:
            candidate_id = f"{base_id}_{suffix}"
            suffix += 1
        src.id = candidate_id
        src.name = new_name or f"{src.name} (Copy)"
        return self.save_scenario(src)
