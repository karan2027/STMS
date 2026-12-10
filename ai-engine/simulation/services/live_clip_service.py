"""
Live Video Clipping -> YOLOv8 Processing -> Existing SUMO Simulation Sync Service.

Reuses:
- Existing MultiStreamManager worker frames (no duplicate camera connections)
- Existing VideoProcessor (YOLOv8 + ByteTrack + TrafficAnalyzer)
- Existing simulation_runner (SUMO + TraCI closed-loop simulation)
"""

import os
import cv2
import time
import uuid
import logging
import subprocess
import threading
from datetime import datetime
from typing import Dict, Any, Optional

from simulation.models.simulation_models import (
    ScenarioConfig,
    SimulationStartRequest,
    DirectionalDistribution,
    VehicleCategoryMix,
)
from simulation.services.simulation_runner import simulation_runner

logger = logging.getLogger("LiveClipToSumo")

_SERVICE_DIR = os.path.dirname(os.path.abspath(__file__))
_OUTPUTS_DIR = os.path.normpath(os.path.join(_SERVICE_DIR, "..", "..", "..", "data", "outputs"))


class LiveClipToSumoService:
    """Manages async jobs that record a live stream clip, run YOLOv8, and feed SUMO."""

    def __init__(self):
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._yolo_lock = threading.Lock()

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def _update_job(self, job_id: str, **fields):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(fields)

    def start_clip_job(
        self,
        multi_stream_manager,
        video_processor,
        stream_id: Optional[str] = None,
        duration_seconds: int = 10,
        approach: str = "NORTH",
        controller_type: str = "adaptive",
        use_gui: bool = False,
    ) -> Dict[str, Any]:
        if multi_stream_manager is None:
            raise RuntimeError("MultiStreamManager is not initialized.")
        if video_processor is None:
            raise RuntimeError("VideoProcessor (YOLOv8) is not initialized.")

        duration_seconds = max(1, min(300, int(duration_seconds)))
        approach_upper = (approach or "NORTH").upper()
        if approach_upper not in ("NORTH", "SOUTH", "EAST", "WEST", "ALL"):
            approach_upper = "NORTH"

        # Resolve target stream without opening any duplicate camera connection
        target_id = stream_id
        with multi_stream_manager._registry_lock:
            if not target_id:
                for sid in multi_stream_manager.streams.keys():
                    w_obj = multi_stream_manager.workers.get(sid)
                    if w_obj and w_obj.compute_health_status() == "LIVE":
                        target_id = sid
                        break
                if not target_id and multi_stream_manager.streams:
                    target_id = next(iter(multi_stream_manager.streams.keys()))
            if not target_id or target_id not in multi_stream_manager.streams:
                raise ValueError("No registered IP Webcam / live stream found. Please register a stream first.")
            stream_cfg = multi_stream_manager.streams[target_id]
            worker = multi_stream_manager.workers.get(target_id)
            stream_status = worker.compute_health_status() if worker else "STOPPED"
            road_id = stream_cfg.get("roadId") or "ROAD001"
            stream_name = stream_cfg.get("name") or target_id

        if stream_status != "LIVE":
            multi_stream_manager.start_stream(target_id)
            # Wait briefly for worker to produce a frame
            deadline = time.time() + 5.0
            while time.time() < deadline:
                with multi_stream_manager._registry_lock:
                    worker = multi_stream_manager.workers.get(target_id)
                if worker is not None:
                    frame, _, _, _ = worker.get_latest_frame_packet()
                    if frame is not None:
                        break
                time.sleep(0.2)

        job_id = f"CLIP_{uuid.uuid4().hex[:10].upper()}"
        job_data = {
            "job_id": job_id,
            "stream_id": target_id,
            "stream_name": stream_name,
            "road_id": road_id,
            "approach": approach_upper,
            "controller_type": controller_type,
            "duration_seconds": duration_seconds,
            "status": "RECORDING",
            "progress": 5,
            "message": f"Recording live stream for {duration_seconds}s...",
            "frames_captured": 0,
            "elapsed_seconds": 0.0,
            "clip_filename": None,
            "processed_video_filename": None,
            "counts": None,
            "traffic": None,
            "sumo_sync": None,
            "error": None,
            "created_at": datetime.now().isoformat(),
        }
        with self._lock:
            self._jobs[job_id] = job_data

        t = threading.Thread(
            target=self._run_pipeline,
            args=(
                job_id,
                multi_stream_manager,
                video_processor,
                target_id,
                road_id,
                duration_seconds,
                approach_upper,
                controller_type,
                use_gui,
            ),
            daemon=True,
        )
        t.start()
        return self.get_job(job_id)

    def _run_pipeline(
        self,
        job_id: str,
        multi_stream_manager,
        video_processor,
        stream_id: str,
        road_id: str,
        duration_seconds: int,
        approach: str,
        controller_type: str,
        use_gui: bool,
    ):
        os.makedirs(_OUTPUTS_DIR, exist_ok=True)
        raw_clip_name = f"live_clip_{job_id}_raw.mp4"
        clip_name = f"live_clip_{job_id}.mp4"
        raw_clip_path = os.path.join(_OUTPUTS_DIR, raw_clip_name)
        clip_path = os.path.join(_OUTPUTS_DIR, clip_name)

        try:
            # 1. Record frames from existing MobileStreamWorker (no duplicate connection)
            with multi_stream_manager._registry_lock:
                worker = multi_stream_manager.workers.get(stream_id)
            if worker is None:
                raise RuntimeError(f"Stream worker '{stream_id}' is not active.")

            first_frame, last_seq, _, _ = worker.get_latest_frame_packet()
            wait_deadline = time.time() + 5.0
            while first_frame is None and time.time() < wait_deadline:
                time.sleep(0.1)
                first_frame, last_seq, _, _ = worker.get_latest_frame_packet()

            if first_frame is None:
                raise RuntimeError(
                    f"No frames received from stream '{stream_id}'. Ensure the IP Webcam is online and streaming."
                )

            h, w = first_frame.shape[:2]
            target_fps = 10.0
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(raw_clip_path, fourcc, target_fps, (w, h))
            if not writer.isOpened():
                raise RuntimeError("Failed to open OpenCV VideoWriter for live clip recording.")

            frames_written = 0
            start_mono = time.monotonic()
            frame_interval = 1.0 / target_fps
            next_tick = start_mono

            try:
                while True:
                    now = time.monotonic()
                    elapsed = now - start_mono
                    if elapsed >= duration_seconds:
                        break

                    frame, seq, _, _ = worker.get_latest_frame_packet()
                    if frame is not None:
                        if frame.shape[1] != w or frame.shape[0] != h:
                            frame = cv2.resize(frame, (w, h))
                        writer.write(frame)
                        frames_written += 1

                    pct = min(40, max(5, int(5 + (elapsed / duration_seconds) * 35)))
                    self._update_job(
                        job_id,
                        elapsed_seconds=round(elapsed, 1),
                        frames_captured=frames_written,
                        progress=pct,
                        message=f"Recording live stream: {min(duration_seconds, round(elapsed, 1))}s / {duration_seconds}s ({frames_written} frames)",
                    )

                    next_tick += frame_interval
                    sleep_for = next_tick - time.monotonic()
                    if sleep_for > 0:
                        time.sleep(sleep_for)
                    else:
                        next_tick = time.monotonic()
            finally:
                writer.release()

            if frames_written == 0:
                raise RuntimeError("Recorded 0 frames from the live stream.")

            # Transcode raw clip to browser-playable H.264 MP4 if ffmpeg is available
            h264_ok = False
            try:
                res = subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", raw_clip_path,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-preset", "fast", "-crf", "23", "-movflags", "+faststart",
                        clip_path,
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=60,
                )
                if res.returncode == 0 and os.path.exists(clip_path) and os.path.getsize(clip_path) > 500:
                    h264_ok = True
                    try:
                        os.remove(raw_clip_path)
                    except OSError:
                        pass
            except Exception:
                pass

            if not h264_ok:
                if os.path.exists(clip_path):
                    os.remove(clip_path)
                os.rename(raw_clip_path, clip_path)

            self._update_job(
                job_id,
                status="PROCESSING_YOLO",
                progress=45,
                elapsed_seconds=float(duration_seconds),
                clip_filename=clip_name,
                message="Clip recorded. Running YOLOv8 vehicle detection...",
            )

            # 2. Process clip with existing VideoProcessor (YOLOv8 + ByteTrack)
            def on_yolo_progress(pct: int, msg: str):
                mapped = min(88, 45 + int((pct / 100.0) * 43))
                self._update_job(job_id, progress=mapped, message=f"YOLOv8: {msg}")

            with self._yolo_lock:
                summary = video_processor.process(
                    clip_path,
                    camera_id=stream_id,
                    road_id=road_id,
                    output_dir=_OUTPUTS_DIR,
                    progress_callback=on_yolo_progress,
                )

            veh = summary.get("vehicles", {})
            corridor = veh.get("corridorMonitored", {})
            line_cross = veh.get("lineCrossings", {})

            # Prefer unique monitored corridor counts (better for short clips where vehicles may not cross line)
            use_corridor = (corridor.get("total", 0) or 0) >= (line_cross.get("total", 0) or 0)
            src_counts = corridor if use_corridor else line_cross

            cars = int(src_counts.get("cars", 0) or 0)
            motorcycles = int(src_counts.get("motorcycles", 0) or 0)
            buses = int(src_counts.get("buses", 0) or 0)
            trucks = int(src_counts.get("trucks", 0) or 0)
            total_vehicles = int(src_counts.get("total", 0) or (cars + motorcycles + buses + trucks))

            counts_payload = {
                "total": total_vehicles,
                "cars": cars,
                "motorcycles": motorcycles,
                "buses": buses,
                "trucks": trucks,
                "peakRoiDensity": int(veh.get("peakRoiDensity", 0) or 0),
                "averageRoiDensity": int(veh.get("averageRoiDensity", 0) or 0),
                "lineCrossingsTotal": int(line_cross.get("total", 0) or 0),
                "uniqueMonitoredTotal": int(corridor.get("total", 0) or 0),
            }
            traffic_info = summary.get("traffic", {})
            processed_filename = summary.get("outputs", {}).get("processedVideoFilename")

            self._update_job(
                job_id,
                status="SYNCING_SUMO",
                progress=92,
                counts=counts_payload,
                traffic=traffic_info,
                processed_video_filename=processed_filename,
                message="YOLOv8 complete. Sending traffic demand to SUMO simulation...",
            )

            # 3. Map extracted traffic data to SUMO ScenarioConfig & start existing simulation_runner
            raw_vph = int(round((max(1, total_vehicles) / max(1, duration_seconds)) * 3600))
            arrival_rate_vph = max(120, min(6000, raw_vph))

            if total_vehicles > 0:
                mix = VehicleCategoryMix(
                    car=round(cars / total_vehicles, 3),
                    motorcycle=round(motorcycles / total_vehicles, 3),
                    auto_rickshaw=0.0,
                    bus=round(buses / total_vehicles, 3),
                    truck=round(trucks / total_vehicles, 3),
                    emergency=0.0,
                )
            else:
                mix = VehicleCategoryMix()

            if approach in ("NORTH", "SOUTH", "EAST", "WEST"):
                dist_dict = {"north": 0.15, "south": 0.15, "east": 0.15, "west": 0.15}
                dist_dict[approach.lower()] = 0.55
                distribution = DirectionalDistribution(**dist_dict)
            else:
                distribution = DirectionalDistribution()

            traffic_vol = (
                "very_high" if arrival_rate_vph >= 2800
                else "high" if arrival_rate_vph >= 1800
                else "medium" if arrival_rate_vph >= 800
                else "low"
            )

            scenario_cfg = ScenarioConfig(
                id=f"live_clip_{job_id.lower()}",
                name=f"Live Clip Sync ({stream_id})",
                description=f"Generated from {duration_seconds}s live clip of {stream_id} ({total_vehicles} vehicles detected).",
                traffic_volume=traffic_vol,
                arrival_rate_vph=arrival_rate_vph,
                duration_seconds=300,
                distribution=distribution,
                vehicle_mix=mix,
            )

            start_req = SimulationStartRequest(
                scenario_id=scenario_cfg.id,
                controller_type=controller_type or "adaptive",
                control_mode="automatic",
                use_gui=use_gui,
                speed_multiplier=1.0,
                custom_config=scenario_cfg,
            )

            sim_snap = simulation_runner.start(start_req)

            self._update_job(
                job_id,
                status="COMPLETED",
                progress=100,
                message="Live clip processed and synchronized with SUMO simulation.",
                sumo_sync={
                    "synced": True,
                    "session_id": sim_snap.get("session_id"),
                    "arrival_rate_vph": arrival_rate_vph,
                    "traffic_volume": traffic_vol,
                    "approach": approach,
                    "controller_type": controller_type,
                    "vehicle_mix": mix.model_dump(),
                    "distribution": distribution.model_dump(),
                },
            )
        except Exception as e:
            logger.exception(f"[{job_id}] LiveClipToSumo pipeline failed: {e}")
            self._update_job(
                job_id,
                status="FAILED",
                error=str(e),
                message=f"Failed: {e}",
            )


live_clip_service = LiveClipToSumoService()
