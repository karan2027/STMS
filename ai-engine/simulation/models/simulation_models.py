"""
Pydantic models and data contracts for SUMO Simulation & TraCI integration.
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class AdaptiveWeights(BaseModel):
    w_queue: float = Field(default=0.35, ge=0.0, le=1.0)
    w_vehicle_count: float = Field(default=0.25, ge=0.0, le=1.0)
    w_waiting_time: float = Field(default=0.20, ge=0.0, le=1.0)
    w_congestion: float = Field(default=0.10, ge=0.0, le=1.0)
    w_arrival_rate: float = Field(default=0.10, ge=0.0, le=1.0)


class SignalTimingsConfig(BaseModel):
    min_green: int = Field(default=10, ge=5, le=60)
    max_green: int = Field(default=45, ge=15, le=120)
    yellow_time: int = Field(default=3, ge=2, le=10)
    all_red_time: int = Field(default=1, ge=0, le=5)
    fixed_ns_green: int = Field(default=25, ge=5, le=120)
    fixed_ew_green: int = Field(default=25, ge=5, le=120)
    max_red_wait: int = Field(default=90, ge=20, le=300)


class VehicleCategoryMix(BaseModel):
    car: float = Field(default=0.40, ge=0.0, le=1.0)
    motorcycle: float = Field(default=0.25, ge=0.0, le=1.0)
    auto_rickshaw: float = Field(default=0.15, ge=0.0, le=1.0)
    bus: float = Field(default=0.08, ge=0.0, le=1.0)
    truck: float = Field(default=0.10, ge=0.0, le=1.0)
    emergency: float = Field(default=0.02, ge=0.0, le=1.0)


class DirectionalDistribution(BaseModel):
    north: float = Field(default=0.25, ge=0.0, le=1.0)
    south: float = Field(default=0.25, ge=0.0, le=1.0)
    east: float = Field(default=0.25, ge=0.0, le=1.0)
    west: float = Field(default=0.25, ge=0.0, le=1.0)


class ScenarioConfig(BaseModel):
    id: str = "balanced"
    name: str = "Balanced Traffic"
    description: str = "Equal traffic across all four approaches."
    traffic_volume: str = "medium"  # low, medium, high, very_high
    arrival_rate_vph: int = Field(default=1200, ge=60, le=6000)
    duration_seconds: int = Field(default=300, ge=30, le=3600)
    distribution: DirectionalDistribution = Field(default_factory=DirectionalDistribution)
    vehicle_mix: VehicleCategoryMix = Field(default_factory=VehicleCategoryMix)
    signal_timings: SignalTimingsConfig = Field(default_factory=SignalTimingsConfig)
    adaptive_weights: AdaptiveWeights = Field(default_factory=AdaptiveWeights)
    surge_approach: Optional[str] = None
    surge_start_sec: Optional[int] = None
    surge_end_sec: Optional[int] = None
    surge_multiplier: float = 2.5
    emergency_spawn_times: List[int] = Field(default_factory=list)
    emergency_approach: str = "EAST"
    seed: int = 42


class SimulationStartRequest(BaseModel):
    scenario_id: str = "balanced"
    controller_type: str = "adaptive"  # "adaptive" | "fixed"
    control_mode: str = "automatic"    # "automatic" | "manual"
    use_gui: bool = False
    speed_multiplier: float = Field(default=1.0, ge=0.5, le=20.0)
    custom_config: Optional[ScenarioConfig] = None


class ManualSignalRequest(BaseModel):
    target_phase: str  # "NS_GREEN" | "EW_GREEN"


class ControlModeRequest(BaseModel):
    mode: str  # "automatic" | "manual"
    controller_type: Optional[str] = None  # "adaptive" | "fixed"


class SpeedRequest(BaseModel):
    speed_multiplier: float = Field(ge=0.5, le=20.0)


class EmergencyTriggerRequest(BaseModel):
    approach: str = "NORTH"
    vehicle_type: str = "emergency"


class ComparisonRequest(BaseModel):
    scenario_id: str = "east_west_heavy"
    duration_seconds: int = Field(default=180, ge=60, le=1200)
    seed: int = 42
    custom_config: Optional[ScenarioConfig] = None


class LaneIncidentRequest(BaseModel):
    approach: str = "NORTH"
    lane_index: int = Field(default=1, ge=0, le=2)
    active: bool = True
