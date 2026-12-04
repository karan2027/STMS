"""
FastAPI Router for SUMO Digital Twin Simulation endpoints.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from simulation.models.simulation_models import (
    ScenarioConfig,
    SimulationStartRequest,
    ManualSignalRequest,
    ControlModeRequest,
    SpeedRequest,
    EmergencyTriggerRequest,
    ComparisonRequest,
    LaneIncidentRequest,
)
from simulation.services.sumo_manager import check_sumo_environment
from simulation.services.simulation_runner import simulation_runner

router = APIRouter(prefix="/simulation", tags=["SUMO Simulation"])


class StepRequest(BaseModel):
    steps: int = 1


class DuplicateScenarioRequest(BaseModel):
    new_id: Optional[str] = None
    new_name: Optional[str] = None


@router.get("/env")
def get_sumo_environment():
    return {"success": True, "data": check_sumo_environment()}


@router.post("/start")
def start_simulation(req: SimulationStartRequest):
    try:
        data = simulation_runner.start(req)
        return {"success": True, "data": data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/pause")
def pause_simulation():
    return {"success": True, "data": simulation_runner.pause()}


@router.post("/resume")
def resume_simulation():
    return {"success": True, "data": simulation_runner.resume()}


@router.post("/stop")
def stop_simulation():
    return {"success": True, "data": simulation_runner.stop()}


@router.post("/restart")
def restart_simulation():
    try:
        return {"success": True, "data": simulation_runner.restart()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reset")
def reset_simulation():
    return {"success": True, "data": simulation_runner.reset()}


@router.post("/step")
def step_simulation(req: StepRequest = StepRequest()):
    try:
        return {"success": True, "data": simulation_runner.step_forward(req.steps)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/speed")
def set_simulation_speed(req: SpeedRequest):
    return {"success": True, "data": simulation_runner.set_speed(req.speed_multiplier)}


@router.get("/status")
def get_simulation_status():
    return {"success": True, "data": simulation_runner.get_status()}


@router.get("/metrics")
def get_simulation_metrics():
    snap = simulation_runner.get_status()
    return {
        "success": True,
        "data": {
            "session_id": snap.get("session_id"),
            "status": snap.get("status"),
            "sim_time": snap.get("sim_time"),
            "metrics": snap.get("metrics"),
            "chart_history": snap.get("chart_history"),
        },
    }


@router.get("/vehicles")
def get_simulation_vehicles():
    snap = simulation_runner.get_status()
    return {
        "success": True,
        "data": {
            "sim_time": snap.get("sim_time"),
            "vehicles": snap.get("vehicles", []),
        },
    }


@router.get("/approaches")
def get_simulation_approaches():
    snap = simulation_runner.get_status()
    return {
        "success": True,
        "data": {
            "sim_time": snap.get("sim_time"),
            "approaches": snap.get("approaches", {}),
        },
    }


@router.get("/signals")
def get_simulation_signals():
    snap = simulation_runner.get_status()
    return {
        "success": True,
        "data": {
            "sim_time": snap.get("sim_time"),
            "signals": snap.get("signals", {}),
            "ai_decision": snap.get("ai_decision", {}),
            "control_mode": snap.get("control_mode"),
            "controller_type": snap.get("controller_type"),
        },
    }


@router.post("/signals/manual")
def manual_signal_control(req: ManualSignalRequest):
    try:
        return {"success": True, "data": simulation_runner.manual_switch_phase(req.target_phase)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/control-mode")
def set_control_mode(req: ControlModeRequest):
    try:
        return {"success": True, "data": simulation_runner.set_control_mode(req.mode, req.controller_type)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/emergency")
def trigger_simulation_emergency(req: EmergencyTriggerRequest):
    try:
        return {"success": True, "data": simulation_runner.inject_emergency_vehicle(req.approach)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/incident")
def toggle_lane_incident(req: LaneIncidentRequest):
    try:
        return {"success": True, "data": simulation_runner.set_lane_incident(req.approach, req.lane_index, req.active)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/scenarios")
def list_scenarios():
    return {"success": True, "data": simulation_runner.scenario_service.list_scenarios()}


@router.post("/scenarios")
def save_scenario(cfg: ScenarioConfig):
    try:
        saved = simulation_runner.scenario_service.save_scenario(cfg)
        return {"success": True, "data": saved}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/scenarios/{scenario_id}/duplicate")
def duplicate_scenario(scenario_id: str, req: DuplicateScenarioRequest = DuplicateScenarioRequest()):
    try:
        dup = simulation_runner.scenario_service.duplicate_scenario(scenario_id, req.new_id, req.new_name)
        return {"success": True, "data": dup}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/scenarios/{scenario_id}")
def delete_scenario(scenario_id: str):
    try:
        deleted = simulation_runner.scenario_service.delete_scenario(scenario_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Scenario not found")
        return {"success": True}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/history")
def get_simulation_history():
    return {"success": True, "data": simulation_runner.sessions_history}


@router.post("/comparison")
def run_fixed_vs_adaptive_comparison(req: ComparisonRequest):
    try:
        result = simulation_runner.run_comparison(req)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
