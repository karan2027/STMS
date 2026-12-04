"""
Dynamic SUMO Route & Traffic Demand Generator.
Generates reproducible .rou.xml and .sumocfg files from ScenarioConfig.
"""

import os
import random
from typing import Dict, List, Optional, Tuple
from simulation.models.simulation_models import ScenarioConfig

ROUTES_DIR = os.path.dirname(__file__)
CONFIG_DIR = os.path.join(os.path.dirname(ROUTES_DIR), "config")
VTYPES_FILE = os.path.join(ROUTES_DIR, "vehicle_types.rou.xml")
DEFAULT_ROU_FILE = os.path.join(ROUTES_DIR, "vehicles.rou.xml")
DEFAULT_SUMOCFG_FILE = os.path.join(CONFIG_DIR, "simulation.sumocfg")

# Valid routes for each incoming approach (straight 60%, right 20%, left 20%)
APPROACH_ROUTES: Dict[str, List[Tuple[str, str, float]]] = {
    "NORTH": [
        ("r_N_S", "N_in S_out", 0.60),
        ("r_N_W", "N_in W_out", 0.20),
        ("r_N_E", "N_in E_out", 0.20),
    ],
    "SOUTH": [
        ("r_S_N", "S_in N_out", 0.60),
        ("r_S_E", "S_in E_out", 0.20),
        ("r_S_W", "S_in W_out", 0.20),
    ],
    "EAST": [
        ("r_E_W", "E_in W_out", 0.60),
        ("r_E_N", "E_in N_out", 0.20),
        ("r_E_S", "E_in S_out", 0.20),
    ],
    "WEST": [
        ("r_W_E", "W_in E_out", 0.60),
        ("r_W_S", "W_in S_out", 0.20),
        ("r_W_N", "W_in N_out", 0.20),
    ],
}


def _weighted_choice(rng: random.Random, items: List[Tuple[str, float]]) -> str:
    total = sum(w for _, w in items)
    if total <= 0:
        return items[0][0]
    pick = rng.uniform(0, total)
    upto = 0.0
    for key, w in items:
        upto += w
        if pick <= upto:
            return key
    return items[-1][0]


def generate_routes_for_scenario(
    config: ScenarioConfig,
    output_rou_path: str = DEFAULT_ROU_FILE,
    output_cfg_path: str = DEFAULT_SUMOCFG_FILE,
    net_file_path: Optional[str] = None,
) -> Tuple[str, str, int]:
    """
    Generate vehicles.rou.xml and simulation.sumocfg for the given ScenarioConfig.
    Returns (rou_path, sumocfg_path, total_vehicles_planned).
    """
    os.makedirs(os.path.dirname(output_rou_path), exist_ok=True)
    os.makedirs(os.path.dirname(output_cfg_path), exist_ok=True)

    rng = random.Random(config.seed)
    duration = int(config.duration_seconds)

    dist_map = {
        "NORTH": max(0.0, config.distribution.north),
        "SOUTH": max(0.0, config.distribution.south),
        "EAST": max(0.0, config.distribution.east),
        "WEST": max(0.0, config.distribution.west),
    }
    dist_sum = sum(dist_map.values()) or 1.0
    norm_dist = {k: v / dist_sum for k, v in dist_map.items()}

    vtype_weights = [
        ("car", max(0.0, config.vehicle_mix.car)),
        ("motorcycle", max(0.0, config.vehicle_mix.motorcycle)),
        ("auto_rickshaw", max(0.0, config.vehicle_mix.auto_rickshaw)),
        ("bus", max(0.0, config.vehicle_mix.bus)),
        ("truck", max(0.0, config.vehicle_mix.truck)),
        ("emergency", max(0.0, config.vehicle_mix.emergency)),
    ]

    base_rate_per_sec = config.arrival_rate_vph / 3600.0
    vehicles: List[Tuple[float, str, str, str]] = []  # (depart, id, type, route_id)
    veh_idx = 0

    surge_app = config.surge_approach.upper() if config.surge_approach else None

    for sec in range(0, duration):
        for app in ["NORTH", "SOUTH", "EAST", "WEST"]:
            rate = base_rate_per_sec * norm_dist[app]
            if (
                surge_app == app
                and config.surge_start_sec is not None
                and config.surge_end_sec is not None
                and config.surge_start_sec <= sec <= config.surge_end_sec
            ):
                rate *= max(1.0, config.surge_multiplier)

            # Poisson-like Bernoulli/multi-spawn per second
            expected = rate
            count = int(expected)
            if rng.random() < (expected - count):
                count += 1

            route_choices = [(r_id, prob) for r_id, _, prob in APPROACH_ROUTES[app]]
            for _ in range(count):
                depart = round(sec + rng.uniform(0.0, 0.9), 2)
                vtype = _weighted_choice(rng, vtype_weights)
                route_id = _weighted_choice(rng, route_choices)
                veh_idx += 1
                vid = f"veh_{app[0]}_{veh_idx:05d}"
                vehicles.append((depart, vid, vtype, route_id))

    # Add scheduled emergency vehicles
    em_app = (config.emergency_approach or "EAST").upper()
    if em_app not in APPROACH_ROUTES:
        em_app = "EAST"
    for idx, t_spawn in enumerate(config.emergency_spawn_times or []):
        if 0 <= t_spawn < duration:
            route_id = APPROACH_ROUTES[em_app][0][0]  # straight route
            vehicles.append((float(t_spawn), f"emg_{em_app[0]}_{idx+1:03d}", "emergency", route_id))

    vehicles.sort(key=lambda x: x[0])

    # Write vehicles.rou.xml
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">'
    ]
    for app, r_list in APPROACH_ROUTES.items():
        for r_id, edges_str, _ in r_list:
            lines.append(f'    <route id="{r_id}" edges="{edges_str}"/>')

    for depart, vid, vtype, route_id in vehicles:
        lines.append(
            f'    <vehicle id="{vid}" type="{vtype}" route="{route_id}" '
            f'depart="{depart:.2f}" departLane="best" departSpeed="max"/>'
        )
    lines.append('</routes>')

    with open(output_rou_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # Write simulation.sumocfg
    if net_file_path is None:
        net_file_path = os.path.join(os.path.dirname(ROUTES_DIR), "network", "intersection.net.xml")

    rel_net = os.path.relpath(net_file_path, os.path.dirname(output_cfg_path)).replace("\\", "/")
    rel_vtypes = os.path.relpath(VTYPES_FILE, os.path.dirname(output_cfg_path)).replace("\\", "/")
    rel_rou = os.path.relpath(output_rou_path, os.path.dirname(output_cfg_path)).replace("\\", "/")

    cfg_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<configuration xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/sumoConfiguration.xsd">
    <input>
        <net-file value="{rel_net}"/>
        <route-files value="{rel_vtypes},{rel_rou}"/>
    </input>
    <time>
        <begin value="0"/>
        <end value="{duration}"/>
        <step-length value="1.0"/>
    </time>
    <processing>
        <time-to-teleport value="-1"/>
        <ignore-route-errors value="true"/>
    </processing>
    <report>
        <verbose value="false"/>
        <no-step-log value="true"/>
    </report>
</configuration>
"""
    with open(output_cfg_path, "w", encoding="utf-8") as f:
        f.write(cfg_xml)

    return output_rou_path, output_cfg_path, len(vehicles)
