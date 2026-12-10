"""
Multi-Stream Ingestion, Perception, and Virtual Signal Decision Manager.
Extends Stage 2 4-way manager to support any N dynamic phone/camera streams,
shared YOLOv8 inference with lock, adaptive frame-skip degrade, connected
safety/violation detectors, and per-junction recommended signal plans.

Note: Signal decisions are ADVISORY ONLY and are never connected to real traffic-light hardware.
"""

import os
import cv2
import time
import yaml
import logging
import threading
import requests
import numpy as np
from collections import deque
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple

from detection.detector import VehicleDetector
from tracking.tracker import VehicleTracker
from counting.counter import VehicleCounter
from speed.estimator import SpeedEstimator
from traffic.analyzer import TrafficAnalyzer
from video.mobile_stream_ingest import (
    MobileStreamWorker,
    grab_snapshot_jpeg,
    _mask_url,
    load_env_camera_configs
)

logger = logging.getLogger("MultiStreamManager")


def classify_signal_light_hsv(frame: np.ndarray, roi_norm: Dict[str, float]) -> str:
    """
    Experimental: Classifies a real traffic light's color inside a normalized bounding box
    [x1, y1, x2, y2] using HSV masks. Returns RED, YELLOW, GREEN, or UNKNOWN.
    """
    if frame is None or not roi_norm:
        return "UNKNOWN"
    try:
        h, w = frame.shape[:2]
        x1 = max(0, min(w - 1, int(float(roi_norm.get("x1", 0)) * w)))
        y1 = max(0, min(h - 1, int(float(roi_norm.get("y1", 0)) * h)))
        x2 = max(0, min(w, int(float(roi_norm.get("x2", 0)) * w)))
        y2 = max(0, min(h, int(float(roi_norm.get("y2", 0)) * h)))
        if (x2 - x1) < 6 or (y2 - y1) < 6:
            return "UNKNOWN"

        crop = frame[y1:y2, x1:x2]
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
        area = float(crop.shape[0] * crop.shape[1])

        red1 = cv2.inRange(hsv, np.array([0, 120, 120]), np.array([10, 255, 255]))
        red2 = cv2.inRange(hsv, np.array([165, 120, 120]), np.array([180, 255, 255]))
        red_ratio = float(np.count_nonzero(cv2.bitwise_or(red1, red2))) / area

        yel_mask = cv2.inRange(hsv, np.array([15, 120, 120]), np.array([35, 255, 255]))
        yel_ratio = float(np.count_nonzero(yel_mask)) / area

        grn_mask = cv2.inRange(hsv, np.array([40, 90, 100]), np.array([95, 255, 255]))
        grn_ratio = float(np.count_nonzero(grn_mask)) / area

        best_color, best_val = max(
            [("RED", red_ratio), ("YELLOW", yel_ratio), ("GREEN", grn_ratio)],
            key=lambda kv: kv[1]
        )
        return best_color if best_val >= 0.06 else "UNKNOWN"
    except Exception:
        return "UNKNOWN"


class MultiStreamManager:
    """
    Unified Multi-Stream Ingestion & Adaptive Control Orchestrator.
    Supports both:
    - Dynamic runtime registration of N streams (1..8+) across junctions or standalone roads.
    - Legacy 4-way constructor signature (stream_sources={"NORTH": ..., ...}) for Stage 2 CLI/tests.
    """

    def __init__(
        self,
        stream_sources: Optional[Dict[str, str]] = None,
        junction_id: str = "JUNC001",
        config_path: str = "config/config.yaml",
        backend_api_url: str = "http://localhost:5000",
        sync_with_backend: bool = True,
        detector: Optional[VehicleDetector] = None
    ):
        self.junction_id = junction_id
        self.stream_sources = stream_sources or {}
        self.backend_api_url = backend_api_url.rstrip("/")
        self.sync_with_backend = sync_with_backend

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cfg_file = os.path.join(base_dir, config_path) if not os.path.isabs(config_path) else config_path
        with open(cfg_file, 'r') as f:
            self.cfg = yaml.safe_load(f)

        ms_cfg = self.cfg.get("multi_stream", {})
        sig_cfg = self.cfg.get("signal_controller", {})
        det_cfg = ms_cfg.get("detectors", {})

        self.max_streams = int(ms_cfg.get("max_streams", 8))
        self.base_process_every_n = max(1, int(ms_cfg.get("process_every_n_frames", 2)))
        self.inference_size = int(ms_cfg.get("inference_size", 416))
        self.target_fps_per_stream = float(ms_cfg.get("target_fps_per_stream", 6.0))
        self.adaptive_degrade = bool(ms_cfg.get("adaptive_degrade", True))
        self.max_adaptive_skip = int(ms_cfg.get("max_adaptive_skip", 8))
        self.stalled_threshold_sec = float(ms_cfg.get("stalled_threshold_seconds", 4.0))
        self.offline_threshold_sec = float(ms_cfg.get("offline_threshold_seconds", 20.0))
        self.preview_max_width = int(ms_cfg.get("preview_max_width", 640))
        self.preview_jpeg_quality = int(ms_cfg.get("preview_jpeg_quality", 42))
        self.preview_max_fps = float(ms_cfg.get("preview_max_fps", 20.0))
        self.render_skipped_frames = bool(ms_cfg.get("render_skipped_frames", True))
        self.http_connect_timeout_sec = float(ms_cfg.get("http_connect_timeout_seconds", 2.5))
        self.http_read_timeout_sec = float(ms_cfg.get("http_read_timeout_seconds", 3.5))

        self.enabled_detectors = {
            "emergency": bool(det_cfg.get("emergency", False)),
            "accident": bool(det_cfg.get("accident", True)),
            "pedestrian": bool(det_cfg.get("pedestrian", True)),
            "animal": bool(det_cfg.get("animal", True)),
            "violation": bool(det_cfg.get("violation", True)),
            "anpr": False,  # Disabled until real OCR engine is integrated
            "signal_light_hsv": bool(det_cfg.get("signal_light_hsv", True)),
        }
        self.require_calibration_for_speed = bool(ms_cfg.get("require_calibration_for_speed", True))

        self.sig_min_green = int(sig_cfg.get("min_green", 10))
        self.sig_max_green = int(sig_cfg.get("max_green", 60))
        self.sig_yellow = int(sig_cfg.get("yellow_time", 3))
        self.sig_all_red = int(sig_cfg.get("all_red_time", 2))
        self.sig_max_red_wait = int(sig_cfg.get("max_red_wait", 120))
        self.sig_fail_safe_green = int(sig_cfg.get("fail_safe_fixed_green", 20))

        self._model_lock = threading.Lock()
        self._model_warming = False
        self._model_warmed = False
        self._registry_lock = threading.RLock()

        if detector is not None:
            self.detector = detector
        else:
            logger.info("Initializing shared YOLOv8 detection model...")
            self.detector = VehicleDetector(
                model_name=self.cfg['detection']['model_name'],
                conf_thresh=self.cfg['detection']['confidence_threshold'],
                iou_thresh=self.cfg['detection']['iou_threshold'],
                target_classes=self.cfg['detection']['target_classes']
            )

        self.model_capabilities = self.detector.get_capabilities()
        self._emergency_alert_cooldown: Dict[str, float] = {}

        # Dynamic stream state dictionaries keyed by stream_id
        self.streams: Dict[str, Dict[str, Any]] = {}
        self.workers: Dict[str, MobileStreamWorker] = {}
        self.trackers: Dict[str, VehicleTracker] = {}
        self.counters: Dict[str, VehicleCounter] = {}
        self.speed_estimators: Dict[str, SpeedEstimator] = {}
        self.analyzers: Dict[str, TrafficAnalyzer] = {}

        self.stream_metrics: Dict[str, Dict[str, Any]] = {}
        self._annotated_jpegs: Dict[str, bytes] = {}
        self._annotated_seq: Dict[str, int] = {}
        self._annotated_conds: Dict[str, threading.Condition] = {}
        self._wake_event = threading.Event()
        self._infer_wake_event = threading.Event()
        self._last_processed_seq: Dict[str, int] = {}
        self._last_preview_seq: Dict[str, int] = {}
        self._minute_history: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._last_cat_totals: Dict[str, Dict[str, int]] = {}
        self._frame_counters: Dict[str, int] = {}
        self._effective_skip: Dict[str, int] = {}
        self._proc_fps_ema: Dict[str, float] = {}
        self._disp_fps_ema: Dict[str, float] = {}
        self._last_disp_mono: Dict[str, float] = {}
        self._last_tracks: Dict[str, List[Dict[str, Any]]] = {}
        self._frame_age_ms: Dict[str, float] = {}
        self._infer_age_ms: Dict[str, float] = {}
        self._infer_time_ms: Dict[str, float] = {}
        self._pipeline_latency_ms: Dict[str, float] = {}
        self._manager_dropped_frames: Dict[str, int] = {}
        self._prev_bboxes: Dict[str, Dict[int, List[float]]] = {}
        self._recent_events: Dict[str, List[Dict[str, Any]]] = {}
        self._crossing_history: Dict[str, deque] = {}
        self._last_line_total: Dict[str, int] = {}
        self._stream_start_ts: Dict[str, float] = {}
        self._processing_errors: Dict[str, List[Dict[str, Any]]] = {}
        self._track_motion: Dict[str, Dict[int, Dict[str, Any]]] = {}
        self._entry_history: Dict[str, deque] = {}
        self._exit_history: Dict[str, deque] = {}
        self._last_dir_totals: Dict[str, Tuple[int, int]] = {}
        self._resumed_counts: Dict[str, int] = {}
        self._ever_stopped_ids: Dict[str, set] = {}

        # Legacy 4-way setup if stream_sources was passed directly
        self.directions = ["NORTH", "SOUTH", "EAST", "WEST"]
        self.approach_telemetry: Dict[str, Dict[str, Any]] = {}
        self._legacy_mode = bool(stream_sources)

        if self._legacy_mode:
            for d in self.directions:
                url = stream_sources.get(d, "data/videos/traffic_road_01.mp4")
                if not os.path.isabs(url) and not url.startswith(("rtsp://", "http://", "https://", "rtmp://")):
                    url = os.path.join(os.path.dirname(base_dir), url)
                self.add_stream({
                    "streamId": d,
                    "name": f"{d} Approach",
                    "url": url,
                    "protocol": "file" if os.path.exists(url) else "rtsp",
                    "roadName": f"Road {d}",
                    "junctionId": self.junction_id,
                    "approach": d,
                    "laneCount": 2,
                }, auto_start=False)
                self.approach_telemetry[d] = self._default_metrics(d, d, f"Road {d}", self.junction_id)
        else:
            # Auto-register any cameras defined via CAMERA_* environment variables
            for env_cam in load_env_camera_configs():
                try:
                    self.add_stream(env_cam, auto_start=env_cam.get("autoStart", False))
                    logger.info(f"Registered camera {env_cam['streamId']} from environment config.")
                except Exception as env_err:
                    logger.warning(f"Failed to register env camera {env_cam.get('streamId')}: {env_err}")

        self.running = False
        self.processing_thread: Optional[threading.Thread] = None
        self.preview_thread: Optional[threading.Thread] = None
        self.last_sync_time = 0.0

    def _default_metrics(self, stream_id: str, approach: str, road_name: str, junction_id: Optional[str]) -> Dict[str, Any]:
        return {
            "streamId": stream_id,
            "approach": approach,
            "roadName": road_name,
            "junctionId": junction_id or "",
            "activeVehicles": 0,
            "queueCount": 0,
            "lineCrossedTotal": 0,
            "intervalCount": 0,
            "vehiclesPerMinute": 0.0,
            "averageSpeedKmh": None if self.require_calibration_for_speed else 0.0,
            "speedStatus": "UNAVAILABLE_UNCALIBRATED" if self.require_calibration_for_speed else "CALIBRATED",
            "speedEstimated": False,
            "flowRateVph": 0.0,
            "densityLevel": "LOW",
            "congestionLevel": "LOW",
            "hasEmergencyVehicle": False,
            "emergencyType": "NONE",
            "emergencyDetectionSupported": self.model_capabilities.get("emergencyClassesSupported", False),
            "accidentDetected": False,
            "animalHazardDetected": False,
            "pedestrianCrosswalkOccupied": False,
            "experimentalSignalLightColor": "UNKNOWN",
            "detections": [],
            "violations": [],
            "classCounts": {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0},
            "countedByCategory": {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0},
            "trafficHistory": [],
            "movingCount": 0,
            "slowMovingCount": 0,
            "stoppedCount": 0,
            "stoppedByCategory": {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0},
            "stoppedVehicles": [],
            "stoppedSessionTotal": 0,
            "resumedMovementCount": 0,
            "entriesTotal": 0,
            "exitsTotal": 0,
            "entriesPerMinute": 0,
            "exitsPerMinute": 0,
            "congestionReason": "Free flow — no active vehicles in monitoring region",
            "streamStatus": "STOPPED",
            "cameraConnected": False,
            "aiDetectionRunning": False,
            "incomingFps": 0.0,
            "processingFps": 0.0,
            "displayedFps": 0.0,
            "effectiveSkip": self.base_process_every_n,
            "frameAgeMs": None,
            "inferAgeMs": None,
            "inferTimeMs": None,
            "streamLatencyMs": None,
            "pipelineLatencyMs": None,
            "droppedFrames": 0,
            "lastFrameAt": None,
            "updatedAt": time.time()
        }

    def _init_stream_pipeline(self, stream_cfg: Dict[str, Any]):
        sid = stream_cfg["streamId"]
        w, h = 1280, 720

        # Counting line
        cl = stream_cfg.get("countingLine") or self.cfg['counting_line']['line_normalized']
        start_pt = cl.get("start", [0.10, 0.60])
        end_pt = cl.get("end", [0.90, 0.60])
        line_start = (int(start_pt[0] * w), int(start_pt[1] * h))
        line_end = (int(end_pt[0] * w), int(end_pt[1] * h))

        # Speed calibration: never invent speed if stream is uncalibrated
        calib = stream_cfg.get("calibration") or {}
        if calib.get("points") and len(calib["points"]) == 2 and calib.get("isCalibrated", False):
            calib_pts = [(int(p[0] * w), int(p[1] * h)) for p in calib["points"]]
            ref_dist = float(calib.get("distanceMeters") or 20.0)
            is_calib = True
        else:
            calib_pts = [(int(p[0] * w), int(p[1] * h)) for p in self.cfg['speed']['calibration_points_normalized']]
            ref_dist = float(self.cfg['speed']['reference_distance_meters'])
            is_calib = False if self.require_calibration_for_speed else bool(self.cfg['speed'].get('is_calibrated', False))

        # Disable synthetic MOG2 motion-blob fallback on real live cameras
        allow_fallback = (stream_cfg.get("protocol") == "file" or self._legacy_mode)
        self.trackers[sid] = VehicleTracker(
            model=self.detector.model,
            tracker_config=self.cfg['tracking']['tracker_type'],
            conf_thresh=self.cfg['detection']['confidence_threshold'],
            iou_thresh=self.cfg['detection']['iou_threshold'],
            target_classes=self.cfg['detection']['target_classes'],
            allow_motion_fallback=allow_fallback,
            imgsz=self.inference_size
        )
        self.counters[sid] = VehicleCounter(
            line_coords=(line_start, line_end),
            direction_a_name=self.cfg['counting_line'].get('direction_a_label', 'Inbound'),
            direction_b_name=self.cfg['counting_line'].get('direction_b_label', 'Outbound')
        )
        self.speed_estimators[sid] = SpeedEstimator(
            is_calibrated=is_calib,
            reference_distance_meters=ref_dist,
            calibration_points=calib_pts,
            fps=15.0
        )
        self.analyzers[sid] = TrafficAnalyzer(
            density_thresholds=self.cfg.get('density_thresholds'),
            congestion_thresholds=self.cfg.get('congestion_thresholds')
        )

        self._last_processed_seq[sid] = 0
        self._last_preview_seq[sid] = 0
        self._minute_history[sid] = {}
        self._last_cat_totals[sid] = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0}
        self._frame_counters[sid] = 0
        self._effective_skip[sid] = self.base_process_every_n
        self._proc_fps_ema[sid] = 0.0
        self._disp_fps_ema[sid] = 0.0
        self._last_disp_mono[sid] = 0.0
        self._last_tracks[sid] = []
        self._frame_age_ms[sid] = 0.0
        self._infer_age_ms[sid] = 0.0
        self._infer_time_ms[sid] = 0.0
        self._pipeline_latency_ms[sid] = 0.0
        self._manager_dropped_frames[sid] = 0
        self._annotated_seq[sid] = 0
        self._annotated_conds.setdefault(sid, threading.Condition())
        self._prev_bboxes[sid] = {}
        self._recent_events[sid] = []
        self._crossing_history[sid] = deque()
        self._last_line_total[sid] = 0
        self._stream_start_ts[sid] = time.time()
        self._processing_errors[sid] = []
        self._track_motion[sid] = {}
        self._entry_history[sid] = deque()
        self._exit_history[sid] = deque()
        self._last_dir_totals[sid] = (0, 0)
        self._resumed_counts[sid] = 0
        self._ever_stopped_ids[sid] = set()

    def _sync_junction_controller(self, junction_id: Optional[str]):
        return

    def _build_worker(self, cfg_entry: Dict[str, Any]) -> MobileStreamWorker:
        return MobileStreamWorker(
            stream_url=cfg_entry["url"],
            camera_id=cfg_entry["streamId"],
            reconnect_interval_sec=1.0,
            max_backoff_sec=30.0,
            stalled_threshold_sec=self.stalled_threshold_sec,
            offline_threshold_sec=self.offline_threshold_sec,
            username=cfg_entry.get("username"),
            password=cfg_entry.get("password"),
            loop_local_file=True,
            protocol=cfg_entry.get("protocol", "mjpeg"),
            connect_timeout_sec=self.http_connect_timeout_sec,
            read_timeout_sec=self.http_read_timeout_sec,
            on_frame_event=self._wake_event,
        )

    def warmup_async(self):
        """Warms up Ultralytics YOLO predictor in background without blocking live preview frames."""
        if self._model_warmed or self._model_warming:
            return
        self._model_warming = True

        def _warm():
            try:
                dummy = np.zeros((64, 64, 3), dtype=np.uint8)
                with self._model_lock:
                    self.detector.model.predict(
                        source=dummy,
                        imgsz=self.inference_size,
                        verbose=False,
                    )
                    self._model_warmed = True
                logger.info("YOLO model warmup completed.")
            except Exception as exc:
                logger.debug(f"YOLO warmup skipped: {exc}")
            finally:
                self._model_warming = False

        t = threading.Thread(target=_warm, daemon=True)
        t.start()

    def add_stream(self, stream_data: Dict[str, Any], auto_start: bool = False) -> Dict[str, Any]:
        with self._registry_lock:
            sid = str(stream_data.get("streamId") or stream_data.get("cameraId") or f"STR_{len(self.streams)+1}")
            url = str(stream_data.get("url") or stream_data.get("streamUrl") or "")
            if not url:
                raise ValueError("Stream url is required")

            if len(self.streams) >= self.max_streams and sid not in self.streams:
                logger.warning(
                    f"Stream count ({len(self.streams)+1}) exceeds configured max_streams ({self.max_streams}); "
                    f"CPU inference latency may degrade."
                )

            # Stop and join existing worker if re-registering to prevent duplicate readers
            old_worker = self.workers.get(sid)
            if old_worker is not None:
                old_worker.stop()
                if old_worker.is_alive():
                    old_worker.join(timeout=1.5)

            approach = str(stream_data.get("approach") or sid).upper()
            junction_id = stream_data.get("junctionId")
            junction_id = junction_id.upper() if junction_id else None
            road_name = str(stream_data.get("roadName") or stream_data.get("name") or sid)

            cfg_entry = {
                "streamId": sid,
                "name": str(stream_data.get("name") or road_name),
                "url": url,
                "maskedUrl": _mask_url(url),
                "protocol": str(stream_data.get("protocol") or "mjpeg"),
                "roadName": road_name,
                "roadId": str(stream_data.get("roadId") or sid),
                "junctionId": junction_id,
                "approach": approach,
                "laneCount": int(stream_data.get("laneCount") or 2),
                "countingLine": stream_data.get("countingLine"),
                "stopLine": stream_data.get("stopLine"),
                "roi": stream_data.get("roi"),
                "calibration": stream_data.get("calibration"),
                "signalLightRoi": stream_data.get("signalLightRoi"),
                "username": stream_data.get("username"),
                "password": stream_data.get("password"),
            }
            self.streams[sid] = cfg_entry
            self._init_stream_pipeline(cfg_entry)
            self.stream_metrics[sid] = self._default_metrics(sid, approach, road_name, junction_id)

            worker = self._build_worker(cfg_entry)
            self.workers[sid] = worker
            self._sync_junction_controller(junction_id)

            if auto_start or bool(stream_data.get("autoStart", False)):
                self.start_stream(sid)

            return self._public_stream_view(sid)

    def remove_stream(self, stream_id: str) -> bool:
        with self._registry_lock:
            if stream_id not in self.streams:
                return False
            worker = self.workers.pop(stream_id, None)
            if worker:
                worker.stop()
                if worker.is_alive():
                    worker.join(timeout=1.5)
            jid = self.streams[stream_id].get("junctionId")
            self.streams.pop(stream_id, None)
            self.trackers.pop(stream_id, None)
            self.counters.pop(stream_id, None)
            self.speed_estimators.pop(stream_id, None)
            self.analyzers.pop(stream_id, None)
            self.stream_metrics.pop(stream_id, None)
            self._annotated_jpegs.pop(stream_id, None)
            self._annotated_seq.pop(stream_id, None)
            cond = self._annotated_conds.pop(stream_id, None)
            if cond is not None:
                with cond:
                    cond.notify_all()
            self._last_processed_seq.pop(stream_id, None)
            self._frame_counters.pop(stream_id, None)
            self._effective_skip.pop(stream_id, None)
            self._proc_fps_ema.pop(stream_id, None)
            self._disp_fps_ema.pop(stream_id, None)
            self._last_disp_mono.pop(stream_id, None)
            self._last_tracks.pop(stream_id, None)
            self._frame_age_ms.pop(stream_id, None)
            self._infer_age_ms.pop(stream_id, None)
            self._infer_time_ms.pop(stream_id, None)
            self._pipeline_latency_ms.pop(stream_id, None)
            self._manager_dropped_frames.pop(stream_id, None)
            self._prev_bboxes.pop(stream_id, None)
            self._recent_events.pop(stream_id, None)
            self._crossing_history.pop(stream_id, None)
            self._last_line_total.pop(stream_id, None)
            self._stream_start_ts.pop(stream_id, None)
            self._processing_errors.pop(stream_id, None)
            self._track_motion.pop(stream_id, None)
            self._entry_history.pop(stream_id, None)
            self._exit_history.pop(stream_id, None)
            self._last_dir_totals.pop(stream_id, None)
            self._resumed_counts.pop(stream_id, None)
            self._ever_stopped_ids.pop(stream_id, None)
            self._sync_junction_controller(jid)
            return True

    def start_stream(self, stream_id: str) -> Dict[str, Any]:
        with self._registry_lock:
            if stream_id not in self.streams:
                raise KeyError(f"Stream {stream_id} not found")
            worker = self.workers.get(stream_id)
            needs_new_worker = (
                worker is None
                or not worker.is_alive()
                or not getattr(worker, "running", False)
                or worker._stop_event.is_set()
            )
            if needs_new_worker:
                if worker is not None and worker.is_alive():
                    worker.stop()
                    worker.join(timeout=1.5)
                self._annotated_jpegs.pop(stream_id, None)
                self._annotated_seq[stream_id] = 0
                cfg_entry = self.streams[stream_id]
                worker = self._build_worker(cfg_entry)
                self.workers[stream_id] = worker
                worker.start()

            if stream_id in self.stream_metrics:
                self.stream_metrics[stream_id]["streamStatus"] = "CONNECTING"

            if not self.running:
                self.start_loop()

            return self.get_stream_status(stream_id)

    def stop_stream(self, stream_id: str) -> Dict[str, Any]:
        with self._registry_lock:
            if stream_id not in self.streams:
                raise KeyError(f"Stream {stream_id} not found")
            worker = self.workers.get(stream_id)
            if worker:
                worker.stop()
                if worker.is_alive():
                    worker.join(timeout=1.5)
            self._annotated_jpegs.pop(stream_id, None)
            cond = self._annotated_conds.get(stream_id)
            if cond is not None:
                with cond:
                    cond.notify_all()
            if stream_id in self.stream_metrics:
                self.stream_metrics[stream_id]["streamStatus"] = "STOPPED"
            return self.get_stream_status(stream_id)

    def start_loop(self):
        if self.running and self.processing_thread and self.processing_thread.is_alive():
            if not (self.preview_thread and self.preview_thread.is_alive()):
                self.preview_thread = threading.Thread(target=self._preview_loop, daemon=True)
                self.preview_thread.start()
            return
        self.running = True
        self.preview_thread = threading.Thread(target=self._preview_loop, daemon=True)
        self.preview_thread.start()
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()

    def start(self):
        """Starts all registered stream workers and the processing loop."""
        self.running = True
        with self._registry_lock:
            for sid, worker in self.workers.items():
                if not worker.is_alive():
                    worker.start()
        self.start_loop()
        logger.info(f"MultiStreamManager started with {len(self.workers)} stream(s)")

    def _public_stream_view(self, stream_id: str) -> Dict[str, Any]:
        cfg = self.streams[stream_id]
        worker_status = self.workers[stream_id].get_status() if stream_id in self.workers else {}
        metrics = self.stream_metrics.get(stream_id, {})
        # Never return password or raw authenticated URL
        return {
            "streamId": cfg["streamId"],
            "name": cfg["name"],
            "url": cfg["maskedUrl"],
            "protocol": cfg["protocol"],
            "roadName": cfg["roadName"],
            "roadId": cfg["roadId"],
            "junctionId": cfg["junctionId"],
            "approach": cfg["approach"],
            "laneCount": cfg["laneCount"],
            "countingLine": cfg.get("countingLine"),
            "stopLine": cfg.get("stopLine"),
            "roi": cfg.get("roi"),
            "calibration": cfg.get("calibration"),
            "signalLightRoi": cfg.get("signalLightRoi"),
            "lastError": worker_status.get("last_error"),
            "health": worker_status,
            "metrics": metrics,
        }

    def list_streams(self) -> List[Dict[str, Any]]:
        with self._registry_lock:
            return [self._public_stream_view(sid) for sid in self.streams]

    def get_stream_status(self, stream_id: str) -> Dict[str, Any]:
        with self._registry_lock:
            if stream_id not in self.streams:
                raise KeyError(f"Stream {stream_id} not found")
            return self._public_stream_view(stream_id)

    def get_snapshot_jpeg(self, stream_id: str) -> Optional[bytes]:
        with self._registry_lock:
            if stream_id not in self.streams:
                return None
            cfg = self.streams[stream_id]
            worker = self.workers.get(stream_id)

        if worker:
            raw_jpg = worker.get_latest_raw_jpeg()
            if raw_jpg is not None:
                return raw_jpg
            frame = worker.get_latest_frame(copy=False)
            if frame is not None:
                ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if ok:
                    return buf.tobytes()

        res = grab_snapshot_jpeg(
            cfg["url"],
            timeout_seconds=4.0,
            username=cfg.get("username"),
            password=cfg.get("password")
        )
        return res["jpeg_bytes"] if res["success"] else None

    def get_annotated_jpeg(self, stream_id: str) -> Optional[bytes]:
        return self._annotated_jpegs.get(stream_id)

    def get_annotated_jpeg_with_seq(self, stream_id: str) -> Tuple[Optional[bytes], int]:
        return self._annotated_jpegs.get(stream_id), self._annotated_seq.get(stream_id, 0)

    def wait_for_annotated_jpeg(
        self, stream_id: str, last_seq: int, timeout: float = 0.25
    ) -> Tuple[Optional[bytes], int]:
        cond = self._annotated_conds.get(stream_id)
        if cond is None:
            return self._annotated_jpegs.get(stream_id), self._annotated_seq.get(stream_id, 0)
        with cond:
            if self._annotated_seq.get(stream_id, 0) == last_seq:
                cond.wait(timeout=timeout)
            return self._annotated_jpegs.get(stream_id), self._annotated_seq.get(stream_id, 0)

    def _render_annotated_preview(
        self,
        sid: str,
        cfg: Dict[str, Any],
        frame: np.ndarray,
        tracks: List[Dict[str, Any]],
        w: int,
        h: int,
        capture_mono: float,
        active_in_roi: int = 0,
        queue_count: int = 0,
        congestion: str = "LOW",
        is_speed_calib: bool = False,
        warming: bool = False,
    ):
        now_mono = time.monotonic()
        if self.preview_max_fps > 0 and self._last_disp_mono.get(sid, 0.0) > 0:
            min_dt = 1.0 / self.preview_max_fps
            if (now_mono - self._last_disp_mono[sid]) < min_dt and not warming:
                return

        if self.preview_max_width > 0 and w > self.preview_max_width:
            scale = self.preview_max_width / float(w)
            pw = self.preview_max_width
            ph = max(180, int(round(h * scale)))
            preview = cv2.resize(frame, (pw, ph), interpolation=cv2.INTER_LINEAR)
        else:
            pw, ph = w, h
            preview = frame.copy()

        sx = pw / float(w)
        sy = ph / float(h)

        roi_norm = cfg.get("roi") or self.cfg['roi']['polygon_normalized']
        roi_poly_p = np.array([[int(p[0] * pw), int(p[1] * ph)] for p in roi_norm], dtype=np.int32)
        cv2.polylines(preview, [roi_poly_p], isClosed=True, color=(255, 230, 0), thickness=1)

        cl = cfg.get("countingLine") or self.cfg['counting_line']['line_normalized']
        lp_s = (int(cl['start'][0] * pw), int(cl['start'][1] * ph))
        lp_e = (int(cl['end'][0] * pw), int(cl['end'][1] * ph))
        cv2.line(preview, lp_s, lp_e, (0, 215, 255), 2)

        if cfg.get("stopLine") and cfg["stopLine"].get("start") and cfg["stopLine"].get("end"):
            sl_s = (int(cfg["stopLine"]["start"][0] * pw), int(cfg["stopLine"]["start"][1] * ph))
            sl_e = (int(cfg["stopLine"]["end"][0] * pw), int(cfg["stopLine"]["end"][1] * ph))
            cv2.line(preview, sl_s, sl_e, (60, 60, 255), 2)

        if cfg.get("signalLightRoi"):
            slr = cfg["signalLightRoi"]
            cv2.rectangle(
                preview,
                (int(slr["x1"] * pw), int(slr["y1"] * ph)),
                (int(slr["x2"] * pw), int(slr["y2"] * ph)),
                (255, 0, 255),
                1
            )

        for trk in tracks:
            bx1, by1, bx2, by2 = trk["bbox"]
            x1, y1, x2, y2 = int(bx1 * sx), int(by1 * sy), int(bx2 * sx), int(by2 * sy)
            m_state = trk.get("movement_state", "STOPPED" if trk.get("is_stationary") else "MOVING")
            if m_state == "STOPPED":
                color = (40, 50, 240)
            elif m_state == "SLOW_MOVING":
                color = (0, 200, 255)
            else:
                color = (60, 220, 50)
            cv2.rectangle(preview, (x1, y1), (x2, y2), color, 1)
            conf_pct = int(round(float(trk.get("confidence", 0.0)) * 100))
            spd_txt = f" {trk.get('speed_kmh', 0):.0f}km/h" if is_speed_calib else ""
            stop_txt = f" STOP {trk.get('stopped_duration_sec', 0):.0f}s" if m_state == "STOPPED" else (" SLOW" if m_state == "SLOW_MOVING" else "")
            lbl = f"#{trk['track_id']} {trk.get('class_name', 'veh')} {conf_pct}%{spd_txt}{stop_txt}"
            cv2.putText(preview, lbl, (x1, max(14, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, color, 1, cv2.LINE_AA)

        approach = cfg["approach"]
        sig_txt = "AI INIT" if warming else "LIVE"
        sig_col = (200, 200, 200) if warming else (50, 220, 80)

        banner_h = max(28, int(round(32 * max(0.75, sy))))
        cv2.rectangle(preview, (0, 0), (pw, banner_h), (14, 17, 23), -1)
        hud = f"{cfg['roadName']} [{approach}] | ROI:{active_in_roi} Q:{queue_count} | {congestion} | {sig_txt}"
        cv2.putText(preview, hud, (8, int(banner_h * 0.68)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, sig_col, 1, cv2.LINE_AA)

        ok, buf = cv2.imencode(".jpg", preview, [int(cv2.IMWRITE_JPEG_QUALITY), self.preview_jpeg_quality])
        if ok:
            done_mono = time.monotonic()
            prev_disp = self._last_disp_mono.get(sid, 0.0)
            if prev_disp > 0:
                dt_disp = max(0.001, done_mono - prev_disp)
                inst_disp = 1.0 / dt_disp
                prev_ema = self._disp_fps_ema.get(sid, 0.0)
                self._disp_fps_ema[sid] = round(inst_disp if prev_ema == 0 else (0.75 * prev_ema + 0.25 * inst_disp), 2)
            self._last_disp_mono[sid] = done_mono

            if capture_mono > 0:
                age_ms = round((done_mono - capture_mono) * 1000.0, 1)
                self._frame_age_ms[sid] = age_ms
                self._pipeline_latency_ms[sid] = age_ms

            self._annotated_jpegs[sid] = buf.tobytes()
            self._annotated_seq[sid] = self._annotated_seq.get(sid, 0) + 1
            cond = self._annotated_conds.get(sid)
            if cond is not None:
                with cond:
                    cond.notify_all()

            if sid in self.stream_metrics:
                self.stream_metrics[sid]["displayedFps"] = self._disp_fps_ema.get(sid, 0.0)
                self.stream_metrics[sid]["frameAgeMs"] = self._frame_age_ms.get(sid)
                self.stream_metrics[sid]["pipelineLatencyMs"] = self._pipeline_latency_ms.get(sid)

    def _prune_track_histories(self, sid: str, active_tracks: List[Dict[str, Any]]):
        active_ids = {trk["track_id"] for trk in active_tracks}
        spd_est = self.speed_estimators.get(sid)
        if spd_est and len(spd_est.track_positions) > 400:
            spd_est.track_positions = {k: v for k, v in spd_est.track_positions.items() if k in active_ids}
            spd_est.stationary_frames = {k: v for k, v in spd_est.stationary_frames.items() if k in active_ids}
        ctr = self.counters.get(sid)
        if ctr and len(ctr.centroid_history) > 400:
            ctr.centroid_history = {k: v for k, v in ctr.centroid_history.items() if k in active_ids}

    def _process_single_stream_frame(self, sid: str, frame: np.ndarray, frame_seq: int, capture_mono: float = 0.0):
        if frame is None or frame.size == 0 or len(frame.shape) < 2 or frame.shape[0] < 16 or frame.shape[1] < 16:
            return
        cfg = self.streams[sid]
        h, w = frame.shape[:2]
        self._frame_counters[sid] = self._frame_counters.get(sid, 0) + 1
        f_idx = self._frame_counters[sid]

        # AI inference runs on its own dedicated thread (_processing_loop); preview
        # rendering is decoupled into _preview_loop so YOLO never blocks video streaming.
        skip = self._effective_skip.get(sid, self.base_process_every_n)
        acquired_model = self._model_lock.acquire(blocking=False)
        if not acquired_model:
            self._manager_dropped_frames[sid] = self._manager_dropped_frames.get(sid, 0) + 1
            return

        # ROI polygon in frame pixels
        roi_norm = cfg.get("roi") or self.cfg['roi']['polygon_normalized']
        roi_poly = np.array([[int(p[0] * w), int(p[1] * h)] for p in roi_norm], dtype=np.int32)

        cl = cfg.get("countingLine") or self.cfg['counting_line']['line_normalized']
        l_start = (int(cl['start'][0] * w), int(cl['start'][1] * h))
        l_end = (int(cl['end'][0] * w), int(cl['end'][1] * h))

        # Keep counter line synced to actual frame dimensions (must be np.ndarray for vector subtraction)
        self.counters[sid].line_start = np.array(l_start, dtype=np.float32)
        self.counters[sid].line_end = np.array(l_end, dtype=np.float32)

        try:
            infer_start_mono = time.monotonic()
            if capture_mono > 0:
                self._infer_age_ms[sid] = round((infer_start_mono - capture_mono) * 1000.0, 1)
            tracks = self.trackers[sid].track_frame(frame)
            self._model_warmed = True
            infer_dt = max(0.001, time.monotonic() - infer_start_mono)
            self._infer_time_ms[sid] = round(infer_dt * 1000.0, 1)
            inst_proc_fps = 1.0 / infer_dt
            prev_ema = self._proc_fps_ema.get(sid, 0.0)
            ema = inst_proc_fps if prev_ema == 0 else (0.75 * prev_ema + 0.25 * inst_proc_fps)
            self._proc_fps_ema[sid] = round(ema, 2)

            # Adaptive degrade when machine cannot keep up
            if self.adaptive_degrade and ema < self.target_fps_per_stream:
                if skip < self.max_adaptive_skip:
                    self._effective_skip[sid] = skip + 1
                    logger.warning(
                        f"[{sid}] Processing FPS ({ema:.1f}) below target ({self.target_fps_per_stream}). "
                        f"Adaptive degrade: skip -> {self._effective_skip[sid]}"
                    )
            elif self.adaptive_degrade and ema > (self.target_fps_per_stream * 1.6) and skip > self.base_process_every_n:
                self._effective_skip[sid] = skip - 1

            # Speed & Counting
            tracks = self.counters[sid].process_tracked_objects(tracks)

            active_in_roi = 0
            queue_count = 0
            speeds = []
            class_breakdown = {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0}
            moving_count = 0
            slow_moving_count = 0
            stopped_count = 0
            stopped_by_category = {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0}
            stopped_vehicles_list = []
            has_emergency = False
            emergency_type = "NONE"
            new_violations = []

            now_motion_ts = time.time()
            frame_h, frame_w = frame.shape[:2]
            frame_diag = float(np.hypot(frame_w, frame_h))
            stationary_tol_px = max(6.0, 0.012 * frame_diag)
            slow_px_per_sec = max(12.0, 0.025 * frame_diag)
            is_speed_calib_loop = self.speed_estimators[sid].is_calibrated
            motion_map = self._track_motion.setdefault(sid, {})
            ever_stopped = self._ever_stopped_ids.setdefault(sid, set())

            for trk in tracks:
                cx, cy = trk['centroid']
                tid = trk['track_id']
                in_roi = cv2.pointPolygonTest(roi_poly, (float(cx), float(cy)), False) >= 0

                cls_name = trk.get('class_name', '').lower()
                if 'motorcycle' in cls_name or 'bike' in cls_name or 'bicycle' in cls_name:
                    cat_key = 'motorcycles'
                elif 'bus' in cls_name:
                    cat_key = 'buses'
                elif 'truck' in cls_name:
                    cat_key = 'trucks'
                else:
                    cat_key = 'cars'

                spd_info = self.speed_estimators[sid].estimate_speed(
                    track_id=tid,
                    current_frame_idx=f_idx,
                    current_centroid=trk['centroid']
                )
                spd = spd_info.get('speed_kmh', 0.0)
                trk['speed_kmh'] = spd

                m_state = motion_map.get(tid)
                if m_state is None:
                    m_state = {
                        "anchor_pos": (float(cx), float(cy)),
                        "last_move_ts": now_motion_ts,
                        "prev_pos": (float(cx), float(cy)),
                        "prev_ts": now_motion_ts,
                        "last_seen_ts": now_motion_ts,
                        "stopped_since_ts": None,
                        "state": "MOVING",
                        "obs_frames": 1,
                    }
                    motion_map[tid] = m_state
                else:
                    m_state["obs_frames"] += 1
                    m_state["last_seen_ts"] = now_motion_ts
                    disp_anchor = float(np.hypot(cx - m_state["anchor_pos"][0], cy - m_state["anchor_pos"][1]))
                    step_dt = max(0.05, now_motion_ts - m_state["prev_ts"])
                    px_per_sec = float(np.hypot(cx - m_state["prev_pos"][0], cy - m_state["prev_pos"][1])) / step_dt
                    m_state["prev_pos"] = (float(cx), float(cy))
                    m_state["prev_ts"] = now_motion_ts

                    if disp_anchor > stationary_tol_px:
                        if m_state["state"] == "STOPPED":
                            self._resumed_counts[sid] = self._resumed_counts.get(sid, 0) + 1
                        m_state["anchor_pos"] = (float(cx), float(cy))
                        m_state["last_move_ts"] = now_motion_ts
                        m_state["stopped_since_ts"] = None
                        if (is_speed_calib_loop and 0 < spd < 15.0) or (not is_speed_calib_loop and px_per_sec < slow_px_per_sec):
                            m_state["state"] = "SLOW_MOVING"
                        else:
                            m_state["state"] = "MOVING"
                    else:
                        if (now_motion_ts - m_state["last_move_ts"]) >= 2.0 and m_state["obs_frames"] >= 2:
                            m_state["state"] = "STOPPED"
                            if m_state["stopped_since_ts"] is None:
                                m_state["stopped_since_ts"] = m_state["last_move_ts"]
                            ever_stopped.add(tid)

                cur_m_state = m_state["state"]
                stop_dur = round(max(0.0, now_motion_ts - m_state["stopped_since_ts"]), 1) if (cur_m_state == "STOPPED" and m_state["stopped_since_ts"]) else 0.0
                trk['movement_state'] = cur_m_state
                trk['is_stationary'] = (cur_m_state == "STOPPED")
                trk['stopped_duration_sec'] = stop_dur

                if in_roi:
                    active_in_roi += 1
                    class_breakdown[cat_key] += 1
                    if spd > 0:
                        speeds.append(spd)
                    if cur_m_state == "STOPPED":
                        stopped_count += 1
                        stopped_by_category[cat_key] += 1
                        queue_count += 1
                        stopped_vehicles_list.append({
                            "trackId": tid,
                            "category": cat_key[:-1] if cat_key != "buses" else "bus",
                            "stoppedStartTime": datetime.fromtimestamp(m_state["stopped_since_ts"]).isoformat() if m_state["stopped_since_ts"] else None,
                            "stoppedDurationSec": stop_dur,
                            "movementState": "STOPPED",
                            "cameraId": sid,
                            "approach": cfg["approach"],
                        })
                    elif cur_m_state == "SLOW_MOVING":
                        slow_moving_count += 1
                    else:
                        moving_count += 1

            # Prune tracks missing > 4s (preserves stopped timers across brief occlusion)
            stale_tids = [k for k, v in motion_map.items() if (now_motion_ts - v["last_seen_ts"]) > 4.0]
            for k in stale_tids:
                motion_map.pop(k, None)

            # Connected detectors (each switchable in config)
            approach = cfg["approach"]
            jid = cfg.get("junctionId")
        finally:
            if acquired_model:
                self._model_lock.release()

        accident_detected = False
        ped_occupied = False
        animal_detected = False
        exp_light = "UNKNOWN"
        if len(self._recent_events.get(sid, [])) > 50:
            del self._recent_events[sid][:-50]

        self._prune_track_histories(sid, tracks)
        self._last_tracks[sid] = tracks

        density = self.analyzers[sid].determine_density_level(active_in_roi)
        is_speed_calib = self.speed_estimators[sid].is_calibrated
        if is_speed_calib:
            avg_speed_out = round(float(np.mean(speeds)), 1) if speeds else 0.0
            speed_status = "CALIBRATED"
            congestion = self.analyzers[sid].determine_congestion_level(avg_speed_out, density) if active_in_roi > 0 else "LOW"
        else:
            avg_speed_out = None
            speed_status = "UNAVAILABLE_UNCALIBRATED"
            # Without calibrated speed, classify congestion directly from ROI density
            congestion = "SEVERE" if density == "VERY_HIGH" else ("HIGH" if density == "HIGH" else ("MODERATE" if density == "MODERATE" else "LOW"))

        counts = self.counters[sid].get_counts(tracker=self.trackers[sid])
        now_ts = time.time()
        new_crossings = max(0, counts["total"] - self._last_line_total.get(sid, 0))
        self._last_line_total[sid] = counts["total"]
        hist = self._crossing_history.setdefault(sid, deque())
        if new_crossings > 0:
            hist.append((now_ts, new_crossings))
        cutoff_60s = now_ts - 60.0
        while hist and hist[0][0] < cutoff_60s:
            hist.popleft()
        interval_count = int(sum(c for _, c in hist))
        vehicles_per_min = float(interval_count)

        dir_a = int(counts.get("direction_a", 0))
        dir_b = int(counts.get("direction_b", 0))
        prev_a, prev_b = self._last_dir_totals.get(sid, (0, 0))
        self._last_dir_totals[sid] = (dir_a, dir_b)
        e_hist = self._entry_history.setdefault(sid, deque())
        x_hist = self._exit_history.setdefault(sid, deque())
        if dir_a > prev_a:
            e_hist.append((now_ts, dir_a - prev_a))
        if dir_b > prev_b:
            x_hist.append((now_ts, dir_b - prev_b))
        while e_hist and e_hist[0][0] < cutoff_60s:
            e_hist.popleft()
        while x_hist and x_hist[0][0] < cutoff_60s:
            x_hist.popleft()
        entries_per_min = int(sum(c for _, c in e_hist))
        exits_per_min = int(sum(c for _, c in x_hist))

        flow_elapsed = max(1.0, now_ts - self._stream_start_ts.setdefault(sid, now_ts))
        flow_vph = self.analyzers[sid].calculate_flow_rate(counts["total"], flow_elapsed)

        # Congestion reason (never confuse a single stopped vehicle with road congestion)
        if active_in_roi == 0:
            congestion_reason = "Free flow — no active vehicles in monitoring region"
        elif stopped_count == 1 and active_in_roi <= 3:
            congestion_reason = "1 stopped vehicle — normal stop, not road congestion"
            if congestion in ("HIGH", "SEVERE"):
                congestion = "LOW"
        elif congestion in ("HIGH", "SEVERE"):
            congestion_reason = f"{stopped_count} stopped & {slow_moving_count} slow-moving out of {active_in_roi} vehicles in ROI"
        else:
            congestion_reason = f"{active_in_roi} active ({moving_count} moving, {slow_moving_count} slow, {stopped_count} stopped)"

        w_obj = self.workers.get(sid)
        w_status = w_obj.compute_health_status() if w_obj else "OFFLINE"
        total_dropped = (w_obj.dropped_frames if w_obj else 0) + self._manager_dropped_frames.get(sid, 0)

        # Cumulative per-category counts from VehicleCounter (each track_id counted once)
        counted_by_cat = {
            "cars": int(counts.get("car", 0)),
            "motorcycles": int(counts.get("motorcycle", 0)),
            "buses": int(counts.get("bus", 0)),
            "trucks": int(counts.get("truck", 0)),
        }
        prev_cat = self._last_cat_totals.setdefault(sid, {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0})
        d_car = max(0, counted_by_cat["cars"] - prev_cat["car"])
        d_moto = max(0, counted_by_cat["motorcycles"] - prev_cat["motorcycle"])
        d_bus = max(0, counted_by_cat["buses"] - prev_cat["bus"])
        d_truck = max(0, counted_by_cat["trucks"] - prev_cat["truck"])
        self._last_cat_totals[sid] = {
            "car": counted_by_cat["cars"],
            "motorcycle": counted_by_cat["motorcycles"],
            "bus": counted_by_cat["buses"],
            "truck": counted_by_cat["trucks"],
        }

        # Real minute-by-minute traffic history bucketed by wall-clock HH:MM
        minute_key = datetime.fromtimestamp(now_ts).strftime("%H:%M")
        m_hist = self._minute_history.setdefault(sid, {})
        if minute_key not in m_hist:
            m_hist[minute_key] = {
                "timeLabel": minute_key,
                "timestamp": int(now_ts // 60 * 60),
                "total": 0,
                "cars": 0,
                "motorcycles": 0,
                "buses": 0,
                "trucks": 0,
            }
            if len(m_hist) > 30:
                oldest_key = next(iter(m_hist))
                m_hist.pop(oldest_key, None)
        bucket = m_hist[minute_key]
        bucket["cars"] += d_car
        bucket["motorcycles"] += d_moto
        bucket["buses"] += d_bus
        bucket["trucks"] += d_truck
        bucket["total"] += (d_car + d_moto + d_bus + d_truck)
        traffic_history = list(m_hist.values())

        live_detections = [
            {
                "trackId": trk["track_id"],
                "className": trk.get("class_name", "vehicle"),
                "confidence": round(float(trk.get("confidence", 0.0)), 3),
                "bbox": trk["bbox"],
                "movementState": trk.get("movement_state", "MOVING"),
                "stoppedDurationSec": trk.get("stopped_duration_sec", 0.0),
            }
            for trk in tracks[:30]
        ]

        metrics = {
            "streamId": sid,
            "approach": approach,
            "roadName": cfg["roadName"],
            "junctionId": jid or "",
            "activeVehicles": active_in_roi,
            "queueCount": queue_count,
            "lineCrossedTotal": counts["total"],
            "intervalCount": interval_count,
            "vehiclesPerMinute": vehicles_per_min,
            "averageSpeedKmh": avg_speed_out,
            "speedStatus": speed_status,
            "speedEstimated": False,
            "flowRateVph": flow_vph,
            "densityLevel": density,
            "congestionLevel": congestion,
            "congestionReason": congestion_reason,
            "hasEmergencyVehicle": has_emergency,
            "emergencyType": emergency_type,
            "emergencyDetectionSupported": self.model_capabilities.get("emergencyClassesSupported", False),
            "accidentDetected": accident_detected,
            "animalHazardDetected": animal_detected,
            "pedestrianCrosswalkOccupied": ped_occupied,
            "experimentalSignalLightColor": exp_light,
            "detections": live_detections,
            "violations": new_violations,
            "classCounts": class_breakdown,
            "countedByCategory": counted_by_cat,
            "trafficHistory": traffic_history,
            "movingCount": moving_count,
            "slowMovingCount": slow_moving_count,
            "stoppedCount": stopped_count,
            "stoppedByCategory": stopped_by_category,
            "stoppedVehicles": stopped_vehicles_list,
            "stoppedSessionTotal": len(self._ever_stopped_ids.get(sid, set())),
            "resumedMovementCount": self._resumed_counts.get(sid, 0),
            "entriesTotal": dir_a,
            "exitsTotal": dir_b,
            "entriesPerMinute": entries_per_min,
            "exitsPerMinute": exits_per_min,
            "streamStatus": w_status,
            "cameraConnected": bool(w_obj.is_connected) if w_obj else False,
            "aiDetectionRunning": bool(self.running and self._model_warmed),
            "incomingFps": float(w_obj.fps) if w_obj else 0.0,
            "processingFps": self._proc_fps_ema.get(sid, 0.0),
            "displayedFps": self._disp_fps_ema.get(sid, 0.0),
            "effectiveSkip": self._effective_skip.get(sid, self.base_process_every_n),
            "frameAgeMs": self._frame_age_ms.get(sid),
            "inferAgeMs": self._infer_age_ms.get(sid),
            "inferTimeMs": self._infer_time_ms.get(sid),
            "streamLatencyMs": float(w_obj.latency_ms) if (w_obj and w_obj.latency_ms is not None) else None,
            "pipelineLatencyMs": self._pipeline_latency_ms.get(sid),
            "droppedFrames": total_dropped,
            "lastFrameAt": w_obj.last_frame_at if w_obj else None,
            "updatedAt": time.time()
        }
        self.stream_metrics[sid] = metrics
        if self._legacy_mode and approach in self.approach_telemetry:
            self.approach_telemetry[approach] = metrics

    def _preview_loop(self):
        """Dedicated low-latency preview loop decoupled from YOLO inference."""
        while self.running:
            self._wake_event.wait(timeout=0.025)
            self._wake_event.clear()
            if not self.running:
                break

            # Signal AI inference thread immediately without blocking preview rendering
            self._infer_wake_event.set()

            with self._registry_lock:
                stream_ids = list(self.streams.keys())

            for sid in stream_ids:
                worker = self.workers.get(sid)
                cfg = self.streams.get(sid)
                if not worker or not cfg:
                    continue
                health = worker.compute_health_status()
                m = self.stream_metrics.get(sid)
                if m is not None:
                    m["streamStatus"] = health
                    m["cameraConnected"] = bool(worker.is_connected)
                    m["incomingFps"] = float(worker.fps)
                    m["streamLatencyMs"] = float(worker.latency_ms) if worker.latency_ms is not None else None
                    m["lastFrameAt"] = worker.last_frame_at
                    m["aiDetectionRunning"] = bool(self.running and self._model_warmed)
                    m["droppedFrames"] = int(worker.dropped_frames) + int(self._manager_dropped_frames.get(sid, 0))

                frame, seq, capture_mono, _ = worker.get_latest_frame_packet()
                if frame is None or seq == self._last_preview_seq.get(sid, 0):
                    continue
                self._last_preview_seq[sid] = seq
                h, w = frame.shape[:2]
                prev_m = self.stream_metrics.get(sid, {})
                try:
                    self._render_annotated_preview(
                        sid,
                        cfg,
                        frame,
                        self._last_tracks.get(sid, []),
                        w,
                        h,
                        capture_mono,
                        active_in_roi=prev_m.get("activeVehicles", 0),
                        queue_count=prev_m.get("queueCount", 0),
                        congestion=prev_m.get("congestionLevel", "LOW"),
                        is_speed_calib=self.speed_estimators[sid].is_calibrated if sid in self.speed_estimators else False,
                        warming=(not self._model_warmed and len(self._last_tracks.get(sid, [])) == 0),
                    )
                except Exception as exc:
                    logger.debug(f"[{sid}] Preview render skipped: {exc}")

    def _processing_loop(self):
        last_controller_tick = 0.0
        while self.running:
            self._infer_wake_event.wait(timeout=0.04)
            self._infer_wake_event.clear()
            if not self.running:
                break

            with self._registry_lock:
                stream_ids = list(self.streams.keys())

            for sid in stream_ids:
                worker = self.workers.get(sid)
                if not worker:
                    continue
                health = worker.compute_health_status()
                if sid in self.stream_metrics:
                    self.stream_metrics[sid]["streamStatus"] = health
                frame, seq, capture_mono, _ = worker.get_latest_frame_packet()
                prev_seq = self._last_processed_seq.get(sid, 0)
                if frame is None or seq == prev_seq:
                    continue
                if prev_seq > 0 and seq > prev_seq + 1:
                    self._manager_dropped_frames[sid] = self._manager_dropped_frames.get(sid, 0) + (seq - prev_seq - 1)
                self._last_processed_seq[sid] = seq
                try:
                    self._process_single_stream_frame(sid, frame, seq, capture_mono=capture_mono)
                except Exception as exc:
                    logger.error(f"[{sid}] Frame processing error (isolated): {exc}")
                    errs = self._processing_errors.setdefault(sid, [])
                    errs.append({"streamId": sid, "error": str(exc), "timestamp": time.time()})
                    if len(errs) > 10:
                        del errs[:-10]

    def get_junction_decision(self, junction_id: str) -> Optional[Dict[str, Any]]:
        return None

    def get_live_overview(self) -> Dict[str, Any]:
        streams = self.list_streams()
        decisions = {}
        recent_errors = []
        for sid, err_list in self._processing_errors.items():
            recent_errors.extend(err_list[-5:])
        for s in streams:
            if s.get("lastError"):
                recent_errors.append({
                    "streamId": s["streamId"],
                    "error": s["lastError"],
                    "timestamp": s.get("lastFrameAt") or time.time()
                })
        recent_errors.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
        return {
            "advisoryNotice": "Live video monitoring & AI vehicle analytics",
            "modelCapabilities": self.model_capabilities,
            "streamsCount": len(streams),
            "streams": streams,
            "junctions": decisions,
            "recentErrors": recent_errors[:20],
            "timestamp": time.time()
        }

    def _sync_phase_with_backend(self, signal_state: Dict[str, Any]):
        try:
            url = f"{self.backend_api_url}/api/junctions/{self.junction_id}/phase"
            payload = {
                "activeDirection": signal_state["activeDirection"],
                "phaseState": signal_state["phaseState"],
                "allocatedGreenSeconds": signal_state["allocatedGreenSeconds"],
                "remainingSeconds": signal_state["remainingSeconds"],
                "signalStates": signal_state["signalStates"]
            }
            requests.put(url, json=payload, timeout=0.8)
        except Exception:
            pass

    def _sync_emergency_with_backend(self, approach: str, vehicle_type: str):
        try:
            url = f"{self.backend_api_url}/api/junctions/{self.junction_id}/emergency"
            payload = {
                "approach": approach,
                "vehicleType": vehicle_type,
                "triggeredBy": "AI_DETECTION"
            }
            requests.post(url, json=payload, timeout=1.0)
        except Exception:
            pass

    def set_simulated_emergency(self, approach: str, vehicle_type: str = "AMBULANCE", duration_seconds: float = 30.0):
        return None

    def clear_simulated_emergency(self, approach: Optional[str] = None):
        return None

    def get_telemetry_snapshot(self) -> Dict[str, Any]:
        return {
            "junctionId": self.junction_id,
            "timestamp": time.time(),
            "approaches": self.approach_telemetry,
        }

    def trigger_emergency(self, approach: str, vehicle_type: str = "AMBULANCE") -> Dict[str, Any]:
        return {"isActive": False}

    def clear_emergency(self) -> Dict[str, Any]:
        return {"isActive": False}

    def stop(self):
        self.running = False
        self._wake_event.set()
        self._infer_wake_event.set()
        if self.preview_thread and self.preview_thread.is_alive():
            self.preview_thread.join(timeout=2.0)
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=2.0)
        with self._registry_lock:
            workers = list(self.workers.values())
        for worker in workers:
            worker.stop()
        for worker in workers:
            if worker.is_alive() and threading.current_thread() is not worker:
                worker.join(timeout=3.0)
        logger.info("MultiStreamManager stopped")
