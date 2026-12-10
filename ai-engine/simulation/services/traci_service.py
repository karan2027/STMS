"""
TraCI Telemetry & Traffic Observation Collector.
Extracts real-time approach-level, network-level, and vehicle-level measurements
from an active SUMO simulation via TraCI.
"""

import math
from collections import deque
from typing import Dict, Any, List, Optional, Set
from traffic.analyzer import TrafficAnalyzer

APPROACH_EDGES = {
    "NORTH": "N_in",
    "SOUTH": "S_in",
    "EAST": "E_in",
    "WEST": "W_in",
}

EDGE_LENGTH_M = 600.0
ALL_CATEGORIES = ["car", "motorcycle", "bus", "truck", "auto_rickshaw", "emergency", "bicycle"]


class TraCITelemetryCollector:
    """Collects and aggregates real SUMO measurements at each simulation step."""

    def __init__(self):
        self.analyzer = TrafficAnalyzer()
        self.reset()

    def reset(self):
        self.total_generated: int = 0
        self.total_completed: int = 0
        self.seen_vehicle_ids: Set[str] = set()
        self.generated_by_category: Dict[str, int] = {c: 0 for c in ALL_CATEGORIES}
        self.approach_seen_ids: Dict[str, Set[str]] = {a: set() for a in APPROACH_EDGES}
        self.approach_arrivals_window: Dict[str, deque] = {a: deque() for a in APPROACH_EDGES}

        # Cumulative performance accumulators for Fixed-Time vs Adaptive comparison
        self.total_wait_samples: float = 0.0
        self.total_wait_count: int = 0
        self.max_waiting_time_seen: float = 0.0
        self.queue_length_samples: List[float] = []
        self.max_queue_length_seen: float = 0.0
        self.speed_samples_kmh: List[float] = []
        self.congestion_steps: int = 0
        self.total_steps: int = 0
        self.prev_halting_ids: Set[str] = set()
        self.total_stops: int = 0
        self.total_co2_mg: float = 0.0
        self.total_fuel_mg: float = 0.0
        self.noise_samples_dba: List[float] = []
        self.emergency_events_logged: List[Dict[str, Any]] = []
        self._logged_em_ids: Set[str] = set()

    def collect(self, traci_conn, sim_time: float) -> Dict[str, Any]:
        """Query TraCI for current simulation step and return unified TrafficObservation."""
        self.total_steps += 1
        departed_ids = traci_conn.simulation.getDepartedIDList()
        arrived_num = traci_conn.simulation.getArrivedNumber()

        self.total_generated += len(departed_ids)
        self.total_completed += arrived_num

        for vid in departed_ids:
            if vid not in self.seen_vehicle_ids:
                self.seen_vehicle_ids.add(vid)
                try:
                    vtype = traci_conn.vehicle.getTypeID(vid)
                except Exception:
                    vtype = "car"
                if vtype in self.generated_by_category:
                    self.generated_by_category[vtype] += 1
                else:
                    self.generated_by_category["car"] += 1

        active_ids = traci_conn.vehicle.getIDList()
        active_by_category: Dict[str, int] = {c: 0 for c in ALL_CATEGORIES}
        vehicles_payload: List[Dict[str, Any]] = []
        current_halting_ids: Set[str] = set()
        closest_emergency: Optional[Dict[str, Any]] = None

        # Per-approach accumulators
        app_vehicles: Dict[str, List[Dict[str, Any]]] = {a: [] for a in APPROACH_EDGES}
        edge_to_app = {v: k for k, v in APPROACH_EDGES.items()}

        for vid in active_ids:
            try:
                vtype = traci_conn.vehicle.getTypeID(vid)
                x, y = traci_conn.vehicle.getPosition(vid)
                angle = traci_conn.vehicle.getAngle(vid)
                speed_ms = traci_conn.vehicle.getSpeed(vid)
                wait_s = traci_conn.vehicle.getWaitingTime(vid)
                lane_id = traci_conn.vehicle.getLaneID(vid)
                road_id = traci_conn.vehicle.getRoadID(vid)
                length_m = traci_conn.vehicle.getLength(vid)
                co2_mg_s = traci_conn.vehicle.getCO2Emission(vid)
                fuel_mg_s = traci_conn.vehicle.getFuelConsumption(vid)
                noise_dba = traci_conn.vehicle.getNoiseEmission(vid)
            except Exception:
                continue

            if co2_mg_s > 0:
                self.total_co2_mg += co2_mg_s
            if fuel_mg_s > 0:
                self.total_fuel_mg += fuel_mg_s
            if noise_dba > 0:
                self.noise_samples_dba.append(noise_dba)

            if vtype in active_by_category:
                active_by_category[vtype] += 1
            else:
                active_by_category["car"] += 1

            speed_kmh = speed_ms * 3.6
            is_halting = speed_ms < 0.5
            if is_halting:
                current_halting_ids.add(vid)
                if vid not in self.prev_halting_ids:
                    self.total_stops += 1

            app = edge_to_app.get(road_id)
            if app:
                if vid not in self.approach_seen_ids[app]:
                    self.approach_seen_ids[app].add(vid)
                    self.approach_arrivals_window[app].append(sim_time)

                app_vehicles[app].append({
                    "id": vid,
                    "type": vtype,
                    "speed_ms": speed_ms,
                    "speed_kmh": speed_kmh,
                    "wait_s": wait_s,
                    "halting": is_halting,
                    "length_m": length_m,
                })

                if vtype == "emergency":
                    dist_m = math.hypot(x, y)
                    if vid not in self._logged_em_ids:
                        self._logged_em_ids.add(vid)
                        self.emergency_events_logged.append({
                            "vehicle_id": vid,
                            "approach": app,
                            "detected_at_sim_time": round(sim_time, 1),
                        })
                    if closest_emergency is None or dist_m < closest_emergency["distance_m"]:
                        closest_emergency = {
                            "id": vid,
                            "type": vtype,
                            "approach": app,
                            "distance_m": round(dist_m, 1),
                        }

            vehicles_payload.append({
                "id": vid,
                "type": vtype,
                "x": round(x, 2),
                "y": round(y, 2),
                "angle": round(angle, 1),
                "speed_kmh": round(speed_kmh, 1),
                "waiting_time": round(wait_s, 1),
                "lane": lane_id,
                "approach": app or "JUNCTION_OR_EXIT",
            })

        self.prev_halting_ids = current_halting_ids

        # Prune 30s sliding arrival window & compute per-approach metrics
        approaches_out: Dict[str, Dict[str, Any]] = {}
        total_waiting_now = 0
        total_queue_m_now = 0.0
        all_speeds_kmh: List[float] = []
        all_waits_s: List[float] = []

        for app, edge_id in APPROACH_EDGES.items():
            win = self.approach_arrivals_window[app]
            while win and (sim_time - win[0]) > 30.0:
                win.popleft()
            arrival_rate_vph = round((len(win) / 30.0) * 3600.0, 1)

            vehs = app_vehicles[app]
            v_count = len(vehs)
            halting_vehs = [v for v in vehs if v["halting"]]
            w_count = len(halting_vehs)
            total_waiting_now += w_count

            # Queue length in meters (sum of halting vehicle lengths + 2m avg gap, divided by 3 lanes for per-lane equivalent or total)
            q_len_m = round(sum(v["length_m"] + 2.0 for v in halting_vehs), 1)
            total_queue_m_now += q_len_m

            avg_spd_kmh = round(sum(v["speed_kmh"] for v in vehs) / v_count, 1) if v_count > 0 else 0.0
            avg_spd_ms = round(avg_spd_kmh / 3.6, 2)
            avg_wait = round(sum(v["wait_s"] for v in vehs) / v_count, 1) if v_count > 0 else 0.0
            max_wait = round(max((v["wait_s"] for v in vehs), default=0.0), 1)

            all_speeds_kmh.extend(v["speed_kmh"] for v in vehs)
            all_waits_s.extend(v["wait_s"] for v in vehs)

            if max_wait > self.max_waiting_time_seen:
                self.max_waiting_time_seen = max_wait
            if q_len_m > self.max_queue_length_seen:
                self.max_queue_length_seen = q_len_m

            density_level = self.analyzer.determine_density_level(v_count)
            congestion_level = "LOW" if v_count == 0 else self.analyzer.determine_congestion_level(avg_spd_kmh, density_level)
            density_vpkm = round((v_count / (EDGE_LENGTH_M / 1000.0)), 1)

            approaches_out[app] = {
                "vehicle_count": v_count,
                "waiting_count": w_count,
                "queue_length_m": q_len_m,
                "average_speed_ms": avg_spd_ms,
                "average_speed_kmh": avg_spd_kmh,
                "average_waiting_time": avg_wait,
                "max_waiting_time": max_wait,
                "density_level": density_level,
                "density_veh_per_km": density_vpkm,
                "congestion_level": congestion_level,
                "arrival_rate_vph": arrival_rate_vph,
                "has_emergency": bool(closest_emergency and closest_emergency["approach"] == app),
            }

        avg_net_speed_kmh = round(sum(all_speeds_kmh) / len(all_speeds_kmh), 1) if all_speeds_kmh else 0.0
        avg_net_wait_s = round(sum(all_waits_s) / len(all_waits_s), 1) if all_waits_s else 0.0
        avg_queue_m = round(total_queue_m_now / 4.0, 1)

        if all_waits_s:
            self.total_wait_samples += sum(all_waits_s)
            self.total_wait_count += len(all_waits_s)
        self.queue_length_samples.append(avg_queue_m)
        if all_speeds_kmh:
            self.speed_samples_kmh.append(avg_net_speed_kmh)

        active_total = len(active_ids)
        congestion_pct = round(min(100.0, (total_waiting_now / max(1, active_total)) * 100.0), 1) if active_total > 0 else 0.0
        if congestion_pct >= 50.0:
            self.congestion_steps += 1

        throughput_vph = round((self.total_completed / max(1.0, sim_time)) * 3600.0, 1) if sim_time > 0 else 0.0

        return {
            "source": "simulation",
            "sim_time": round(sim_time, 1),
            "approaches": approaches_out,
            "emergency_vehicle": closest_emergency,
            "vehicles": vehicles_payload,
            "metrics": {
                "total_vehicles_generated": self.total_generated,
                "total_vehicles_active": active_total,
                "total_vehicles_completed": self.total_completed,
                "total_vehicles_waiting": total_waiting_now,
                "active_by_category": active_by_category,
                "generated_by_category": dict(self.generated_by_category),
                "average_speed_kmh": avg_net_speed_kmh,
                "average_waiting_time": avg_net_wait_s,
                "max_waiting_time": round(self.max_waiting_time_seen, 1),
                "average_queue_length_m": avg_queue_m,
                "max_queue_length_m": round(self.max_queue_length_seen, 1),
                "congestion_percentage": congestion_pct,
                "throughput_vph": throughput_vph,
                "total_stops": self.total_stops,
                "total_co2_g": round(self.total_co2_mg / 1000.0, 2),
                "total_fuel_ml": round(self.total_fuel_mg / 740.0, 2),  # ~0.74 g/mL fuel density
                "average_noise_dba": round(sum(self.noise_samples_dba[-100:]) / max(1, len(self.noise_samples_dba[-100:])), 1) if self.noise_samples_dba else 0.0,
            },
        }

    def get_summary_report(self, sim_time: float) -> Dict[str, Any]:
        """Return aggregate session performance metrics for history & comparison."""
        avg_wait = round(self.total_wait_samples / self.total_wait_count, 2) if self.total_wait_count > 0 else 0.0
        avg_queue = round(sum(self.queue_length_samples) / len(self.queue_length_samples), 2) if self.queue_length_samples else 0.0
        avg_speed = round(sum(self.speed_samples_kmh) / len(self.speed_samples_kmh), 2) if self.speed_samples_kmh else 0.0
        throughput_vph = round((self.total_completed / max(1.0, sim_time)) * 3600.0, 1) if sim_time > 0 else 0.0
        return {
            "sim_duration_seconds": round(sim_time, 1),
            "total_vehicles_generated": self.total_generated,
            "total_vehicles_completed": self.total_completed,
            "average_waiting_time": avg_wait,
            "total_waiting_time": round(self.total_wait_samples, 1),
            "max_waiting_time": round(self.max_waiting_time_seen, 2),
            "average_queue_length_m": avg_queue,
            "max_queue_length_m": round(self.max_queue_length_seen, 2),
            "average_speed_kmh": avg_speed,
            "throughput_vph": throughput_vph,
            "congestion_duration_seconds": self.congestion_steps,
            "total_stops": self.total_stops,
            "total_co2_g": round(self.total_co2_mg / 1000.0, 2),
            "total_fuel_ml": round(self.total_fuel_mg / 740.0, 2),
            "average_noise_dba": round(sum(self.noise_samples_dba) / len(self.noise_samples_dba), 1) if self.noise_samples_dba else 0.0,
            "emergency_events": list(self.emergency_events_logged),
        }
