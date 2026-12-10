import os
import cv2
import glob
import json
import time
import queue
import random
import shutil
import socket
import logging
import threading
import subprocess
import urllib.parse
import requests
from requests.adapters import HTTPAdapter
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Callable, Tuple, List
import numpy as np

logger = logging.getLogger("MobileStreamIngest")

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}


class _TcpNoDelayAdapter(HTTPAdapter):
    """HTTPAdapter that enables TCP_NODELAY on underlying sockets for low-latency MJPEG reads."""

    def init_poolmanager(self, *args, **kwargs):
        socket_options = list(kwargs.pop("socket_options", None) or [])
        socket_options.append((socket.IPPROTO_TCP, socket.TCP_NODELAY, 1))
        kwargs["socket_options"] = socket_options
        return super().init_poolmanager(*args, **kwargs)


class MjpegStreamParser:
    """
    Incremental multipart/x-mixed-replace JPEG frame parser.
    Extracts complete JPEG payloads bounded by SOI (0xFFD8) and EOI (0xFFD9),
    discarding multipart headers and capping buffer growth on malformed streams.
    """

    SOI = b"\xff\xd8"
    EOI = b"\xff\xd9"

    def __init__(self, max_buffer_bytes: int = 4 * 1024 * 1024, min_jpeg_bytes: int = 128):
        self.max_buffer_bytes = int(max_buffer_bytes)
        self.min_jpeg_bytes = int(min_jpeg_bytes)
        self._buf = bytearray()
        self.corrupted_frames = 0

    def reset(self):
        self._buf.clear()

    def feed(self, chunk: bytes) -> List[bytes]:
        if not chunk:
            return []
        self._buf.extend(chunk)
        frames: List[bytes] = []

        while True:
            soi = self._buf.find(self.SOI)
            if soi == -1:
                # Keep trailing 0xFF in case SOI spans chunk boundary
                if len(self._buf) > 1:
                    keep_ff = self._buf.endswith(b"\xff")
                    self._buf.clear()
                    if keep_ff:
                        self._buf.append(0xFF)
                break

            if soi > 0:
                del self._buf[:soi]

            eoi = self._buf.find(self.EOI, 2)
            if eoi == -1:
                if len(self._buf) > self.max_buffer_bytes:
                    self.corrupted_frames += 1
                    self._buf.clear()
                break

            frame_bytes = bytes(self._buf[: eoi + 2])
            del self._buf[: eoi + 2]
            if len(frame_bytes) >= self.min_jpeg_bytes:
                frames.append(frame_bytes)
            else:
                self.corrupted_frames += 1

        return frames


def is_youtube_url(url: str) -> bool:
    """Returns True if URL points to youtube.com or youtu.be."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urllib.parse.urlsplit(url.strip())
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        return host in YOUTUBE_HOSTS or host.endswith(".youtube.com")
    except Exception:
        return False


def _find_yt_dlp() -> Optional[str]:
    direct = shutil.which("yt-dlp")
    if direct and os.path.exists(direct):
        return direct
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        matches = glob.glob(os.path.join(local_app, "Microsoft", "WinGet", "Packages", "yt-dlp.yt-dlp*", "yt-dlp.exe"))
        if matches and os.path.exists(matches[0]):
            return matches[0]
    return None


def resolve_youtube_stream_url(
    youtube_url: str,
    max_height: int = 720,
    timeout_seconds: float = 12.0
) -> Dict[str, Any]:
    """
    Uses locally installed yt-dlp (no shell, no anti-bot bypass) to resolve a public
    YouTube live/video page URL into a direct OpenCV/FFmpeg-readable stream URL.
    """
    if not is_youtube_url(youtube_url):
        return {"success": False, "stream_url": None, "error": "Not a valid YouTube URL"}

    yt_dlp_bin = _find_yt_dlp()
    if yt_dlp_bin:
        cmd = [yt_dlp_bin]
    else:
        import sys
        cmd = [sys.executable, "-m", "yt_dlp"]

    fmt = f"best[height<={int(max_height)}][ext=mp4]/best[height<={int(max_height)}]/best"
    full_cmd = cmd + ["--no-playlist", "--no-warnings", "-g", "-f", fmt, youtube_url.strip()]
    try:
        proc = subprocess.run(full_cmd, capture_output=True, text=True, timeout=timeout_seconds)
    except FileNotFoundError:
        return {
            "success": False,
            "stream_url": None,
            "error": "yt-dlp is not installed on this host. Install yt-dlp to ingest YouTube URLs."
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "stream_url": None, "error": "yt-dlp stream resolution timed out"}
    except Exception as exc:
        return {"success": False, "stream_url": None, "error": f"yt-dlp error: {exc}"}

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        low = err.lower()
        if "sign in" in low or "confirm you're not a bot" in low or "captcha" in low:
            return {
                "success": False,
                "stream_url": None,
                "error": "YouTube blocked extraction with a sign-in or anti-bot verification prompt."
            }
        return {"success": False, "stream_url": None, "error": err or f"yt-dlp exited with code {proc.returncode}"}

    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip().startswith(("http://", "https://"))]
    if not lines:
        return {"success": False, "stream_url": None, "error": "yt-dlp returned no playable stream URL"}
    return {"success": True, "stream_url": lines[0], "error": None}


def _mask_url(url: str) -> str:
    """Masks embedded userinfo credentials before logging or returning status."""
    try:
        parsed = urllib.parse.urlsplit(url)
        if parsed.username or parsed.password:
            host = parsed.hostname or ""
            port = f":{parsed.port}" if parsed.port else ""
            netloc = f"***:***@{host}{port}"
            return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))
    except Exception:
        pass
    return url


def _inject_credentials(url: str, username: Optional[str] = None, password: Optional[str] = None) -> str:
    """Injects optional basic/RTSP auth into URL only for OpenCV capture opening."""
    if not username and not password:
        return url
    try:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme in ("http", "https", "rtsp", "rtsps", "rtmp") and not parsed.username:
            u = urllib.parse.quote(username or "", safe="")
            p = urllib.parse.quote(password or "", safe="")
            host = parsed.hostname or ""
            port = f":{parsed.port}" if parsed.port else ""
            netloc = f"{u}:{p}@{host}{port}"
            return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))
    except Exception:
        pass
    return url


class MobileStreamWorker(threading.Thread):
    """
    Ingests live network video with strict latest-frame-first semantics.
    Primary live transport: persistent HTTP multipart MJPEG (Tailscale IP Webcam).
    Features:
    - Single latest-frame slot (max 1 pending frame; drops outdated frames immediately).
    - Lazy JPEG decode on consumption so overwritten MJPEG frames cost zero decode CPU.
    - Persistent HTTP keep-alive session with TCP_NODELAY and tight connect/read timeouts.
    - Exponential backoff with jitter (1s -> 2s -> 4s ... up to max_backoff_sec).
    - Health state tracking: CONNECTING, LIVE, STALLED, OFFLINE, STOPPED.
    - Never logs passwords or stream keys.
    """

    def __init__(
        self,
        stream_url: str,
        camera_id: str = "CAM_MOBILE",
        reconnect_interval_sec: float = 1.0,
        max_backoff_sec: float = 30.0,
        stalled_threshold_sec: float = 4.0,
        offline_threshold_sec: float = 20.0,
        username: Optional[str] = None,
        password: Optional[str] = None,
        loop_local_file: bool = True,
        frame_callback: Optional[Callable[[np.ndarray], None]] = None,
        protocol: str = "mjpeg",
        connect_timeout_sec: float = 2.5,
        read_timeout_sec: float = 3.5,
        on_frame_event: Optional[threading.Event] = None
    ):
        super().__init__(daemon=True)
        self.stream_url = stream_url
        self.masked_url = _mask_url(stream_url)
        self._effective_url = _inject_credentials(stream_url, username, password)
        self.camera_id = camera_id
        self.protocol = (protocol or "mjpeg").lower()
        self.base_reconnect_sec = max(0.5, float(reconnect_interval_sec))
        self.max_backoff_sec = max(self.base_reconnect_sec, float(max_backoff_sec))
        self.stalled_threshold_sec = float(stalled_threshold_sec)
        self.offline_threshold_sec = float(offline_threshold_sec)
        self.connect_timeout_sec = max(0.5, float(connect_timeout_sec))
        self.read_timeout_sec = max(0.5, float(read_timeout_sec))
        self.loop_local_file = loop_local_file
        self.frame_callback = frame_callback
        self.on_frame_event = on_frame_event

        self.running = False
        self._stop_event = threading.Event()
        self._new_frame_event = threading.Event()
        self.is_connected = False
        self._state = "STOPPED"
        self.last_frame_time = 0.0
        self.last_frame_mono = 0.0
        self.last_frame_at: Optional[str] = None
        self.first_connect_attempt = 0.0
        self.first_frame_ms: Optional[float] = None

        # Strictly single latest-frame slot (max 1 pending frame)
        self._frame_lock = threading.Lock()
        self._latest_frame: Optional[np.ndarray] = None
        self._latest_raw_jpeg: Optional[bytes] = None
        self._latest_frame_seq = 0
        self._decoded_seq = 0
        self._last_consumed_seq = 0
        self._latest_capture_mono = 0.0
        self.frame_queue = queue.Queue(maxsize=1)

        self._http_lock = threading.Lock()
        self._active_response: Optional[requests.Response] = None
        self._http_session: Optional[requests.Session] = None

        self.frame_count = 0
        self.corrupted_frames = 0
        self.dropped_frames = 0
        self.reconnect_attempts = 0
        self.fps = 0.0
        self.reported_fps = 25.0
        self.latency_ms = 0.0
        self.net_read_ms = 0.0
        self.width = 1280
        self.height = 720
        self.last_error: Optional[str] = None

    def _is_local_file(self) -> bool:
        return not (
            self.stream_url.startswith("http://")
            or self.stream_url.startswith("https://")
            or self.stream_url.startswith("rtsp://")
            or self.stream_url.startswith("rtsps://")
            or self.stream_url.startswith("rtmp://")
        )

    def _is_http_mjpeg(self) -> bool:
        if self._is_local_file():
            return False
        if is_youtube_url(self.stream_url):
            return False
        if self.protocol in ("rtsp", "rtsps", "rtmp_mediamtx", "http_snapshot"):
            return False
        return self.stream_url.startswith(("http://", "https://"))

    def _create_http_session(self) -> requests.Session:
        sess = requests.Session()
        adapter = _TcpNoDelayAdapter(pool_connections=2, pool_maxsize=2, max_retries=0)
        sess.mount("http://", adapter)
        sess.mount("https://", adapter)
        sess.headers.update({
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Connection": "keep-alive",
        })
        return sess

    def _close_active_http(self):
        with self._http_lock:
            resp = self._active_response
            self._active_response = None
            sess = self._http_session
            self._http_session = None
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass
        if sess is not None:
            try:
                sess.close()
            except Exception:
                pass

    def _publish_latest_slot(
        self,
        *,
        frame: Optional[np.ndarray],
        raw_jpeg: Optional[bytes],
        capture_mono: float,
        burst_dropped: int = 0,
    ) -> int:
        with self._frame_lock:
            if self._latest_frame_seq > self._last_consumed_seq:
                self.dropped_frames += 1
            if burst_dropped > 0:
                self.dropped_frames += burst_dropped
            self._latest_frame_seq += 1
            seq = self._latest_frame_seq
            self._latest_frame = frame
            self._latest_raw_jpeg = raw_jpeg
            self._decoded_seq = seq if frame is not None else 0
            self._latest_capture_mono = capture_mono

        self._new_frame_event.set()
        if self.on_frame_event is not None:
            self.on_frame_event.set()
        return seq

    def _record_frame_timing(self, now_wall: float, now_mono: float, read_ms: float):
        if self.last_frame_mono > 0:
            dt = max(0.001, now_mono - self.last_frame_mono)
            inst_fps = 1.0 / dt
            self.fps = round(inst_fps if self.fps == 0 else (0.75 * self.fps + 0.25 * inst_fps), 1)
        elif self.reported_fps:
            self.fps = round(self.reported_fps, 1)

        if self.first_frame_ms is None and self.first_connect_attempt > 0:
            self.first_frame_ms = round((now_wall - self.first_connect_attempt) * 1000.0, 1)

        self.net_read_ms = round(read_ms, 1)
        self.latency_ms = self.net_read_ms
        self.last_frame_time = now_wall
        self.last_frame_mono = now_mono
        self.last_frame_at = datetime.now(timezone.utc).isoformat()
        self.frame_count += 1
        self._state = "LIVE"

    def start(self):
        self.running = True
        self._stop_event.clear()
        self._state = "CONNECTING"
        if self.first_connect_attempt <= 0:
            self.first_connect_attempt = time.time()
        super().start()

    def _iter_low_latency_chunks(self, resp: requests.Response, chunk_size: int = 32768):
        """
        Yields socket chunks immediately via HTTPResponse.read1() when not chunked-encoded,
        preventing BufferedReader.read(N) from blocking until N bytes accumulate across multiple frames.
        """
        te = (resp.headers.get("Transfer-Encoding") or "").lower()
        ce = (resp.headers.get("Content-Encoding") or "").lower()
        if "chunked" in te or ce or not hasattr(resp.raw, "read1"):
            yield from resp.iter_content(chunk_size=4096)
            return
        while self.running and not self._stop_event.is_set():
            chunk = resp.raw.read1(chunk_size)
            if not chunk:
                break
            yield chunk

    def _run_http_mjpeg_session(self, open_start: float) -> float:
        """
        Reads an HTTP multipart/x-mixed-replace MJPEG stream over a persistent socket,
        keeping only the newest complete JPEG frame per burst and decoding lazily on consume.
        Returns updated backoff seconds on disconnect.
        """
        parser = MjpegStreamParser()
        sess = self._create_http_session()
        with self._http_lock:
            self._http_session = sess

        resp = None
        try:
            resp = sess.get(
                self._effective_url,
                stream=True,
                timeout=(self.connect_timeout_sec, self.read_timeout_sec),
            )
            if resp.status_code >= 400:
                raise requests.HTTPError(f"HTTP {resp.status_code} from stream endpoint")

            with self._http_lock:
                self._active_response = resp

            self.is_connected = True
            self.last_error = None
            open_ms = round((time.time() - open_start) * 1000.0, 1)
            self.latency_ms = open_ms
            logger.info(f"[{self.camera_id}] HTTP MJPEG connected in {open_ms:.1f}ms ({self.masked_url})")

            chunk_start = time.monotonic()
            for chunk in self._iter_low_latency_chunks(resp, chunk_size=32768):
                if not self.running or self._stop_event.is_set():
                    break
                if not chunk:
                    continue

                jpegs = parser.feed(chunk)
                self.corrupted_frames = parser.corrupted_frames
                if not jpegs:
                    continue

                now_mono = time.monotonic()
                now_wall = time.time()
                read_ms = (now_mono - chunk_start) * 1000.0
                chunk_start = now_mono

                # Keep strictly the newest JPEG in any multi-frame socket burst
                newest_jpeg = jpegs[-1]
                burst_dropped = len(jpegs) - 1

                decoded_frame: Optional[np.ndarray] = None
                if self.frame_count == 0 or self.frame_callback is not None:
                    arr = np.frombuffer(newest_jpeg, dtype=np.uint8)
                    decoded_frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if (
                        decoded_frame is None
                        or decoded_frame.size == 0
                        or len(decoded_frame.shape) < 2
                        or decoded_frame.shape[0] < 16
                        or decoded_frame.shape[1] < 16
                    ):
                        self.corrupted_frames += 1
                        continue
                    self.height, self.width = decoded_frame.shape[:2]

                self._record_frame_timing(now_wall, now_mono, read_ms)
                self._publish_latest_slot(
                    frame=decoded_frame,
                    raw_jpeg=newest_jpeg,
                    capture_mono=now_mono,
                    burst_dropped=burst_dropped,
                )

                if self.frame_callback and decoded_frame is not None:
                    try:
                        self.frame_callback(decoded_frame)
                    except Exception as e:
                        logger.error(f"[{self.camera_id}] Error in frame callback: {e}")

            return self.base_reconnect_sec
        finally:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            self._close_active_http()

    def run(self):
        self.running = True
        self._stop_event.clear()
        self._state = "CONNECTING"
        self.first_connect_attempt = time.time()
        backoff = self.base_reconnect_sec
        logger.info(f"[{self.camera_id}] Starting ingestion worker for stream: {self.masked_url}")

        # Set OpenCV FFMPEG capture timeout env hints (microseconds) so non-MJPEG streams unblock quickly
        os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp|stimeout;4000000|rw_timeout;4000000")

        while self.running and not self._stop_event.is_set():
            open_start = time.time()

            if self._is_http_mjpeg():
                try:
                    backoff = self._run_http_mjpeg_session(open_start)
                    if not self.running or self._stop_event.is_set():
                        break
                    self.last_error = self.last_error or "MJPEG stream ended (EOF)"
                except Exception as exc:
                    self.last_error = f"{type(exc).__name__}: {exc}"
                    logger.warning(f"[{self.camera_id}] HTTP MJPEG stream error: {self.last_error}")

                self.is_connected = False
                if self.running and not self._stop_event.is_set():
                    self.reconnect_attempts += 1
                    elapsed_down = time.time() - (self.last_frame_time or self.first_connect_attempt)
                    self._state = "OFFLINE" if elapsed_down >= self.offline_threshold_sec else "STALLED"
                    wait_sec = min(self.max_backoff_sec, backoff * (1.0 + random.uniform(0.0, 0.2)))
                    logger.info(f"[{self.camera_id}] Reconnecting HTTP MJPEG in {wait_sec:.2f}s...")
                    self._stop_event.wait(wait_sec)
                    backoff = min(self.max_backoff_sec, backoff * 2.0)
                continue

            is_yt = is_youtube_url(self.stream_url)
            if is_yt:
                yt_res = resolve_youtube_stream_url(self.stream_url)
                if not yt_res["success"]:
                    self.is_connected = False
                    self.reconnect_attempts += 1
                    elapsed_down = time.time() - (self.last_frame_time or self.first_connect_attempt)
                    self._state = "OFFLINE" if elapsed_down >= self.offline_threshold_sec else "CONNECTING"
                    self.last_error = yt_res["error"]
                    logger.warning(f"[{self.camera_id}] YouTube resolution failed: {self.last_error}. Retrying in {backoff:.1f}s...")
                    self._stop_event.wait(backoff)
                    backoff = min(self.max_backoff_sec, backoff * 2.0)
                    continue
                capture_url = yt_res["stream_url"]
            else:
                capture_url = self._effective_url

            cap_params = []
            if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
                cap_params.extend([cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000 if is_yt else int(self.connect_timeout_sec * 1000)])
            if hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
                cap_params.extend([cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000 if is_yt else int(self.read_timeout_sec * 1000)])
            if not self._is_local_file() and cap_params and hasattr(cv2, "CAP_FFMPEG"):
                try:
                    cap = cv2.VideoCapture(capture_url, cv2.CAP_FFMPEG, cap_params)
                except Exception:
                    cap = cv2.VideoCapture(capture_url)
            else:
                cap = cv2.VideoCapture(capture_url)
            if not cap.isOpened():
                try:
                    cap.release()
                except Exception:
                    pass
                self.is_connected = False
                self.reconnect_attempts += 1
                elapsed_down = time.time() - (self.last_frame_time or self.first_connect_attempt)
                self._state = "OFFLINE" if elapsed_down >= self.offline_threshold_sec else "CONNECTING"
                self.last_error = f"Cannot connect to {self.masked_url}. Check stream URL and network."
                logger.warning(f"[{self.camera_id}] Connection failed: {self.last_error}. Retrying in {backoff:.1f}s...")
                self._stop_event.wait(backoff)
                backoff = min(self.max_backoff_sec, backoff * 2.0)
                continue

            if not self._is_local_file() and hasattr(cv2, "CAP_PROP_BUFFERSIZE"):
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except Exception:
                    pass

            self.is_connected = True
            self.last_error = None
            backoff = self.base_reconnect_sec
            self.reported_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
            self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
            open_latency = (time.time() - open_start) * 1000.0
            self.latency_ms = round(open_latency, 1)
            logger.info(f"[{self.camera_id}] Stream connected successfully! ({self.width}x{self.height} @ {self.reported_fps:.1f} FPS)")

            is_file = self._is_local_file()
            file_delay = (1.0 / max(5.0, min(60.0, self.reported_fps))) if is_file else 0.0

            while self.running and not self._stop_event.is_set():
                grab_start_mono = time.monotonic()
                ret, frame = cap.read()
                if not ret or frame is None:
                    if is_file and self.loop_local_file:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    logger.warning(f"[{self.camera_id}] Frame grab failed. Stream may have dropped.")
                    self.last_error = "Frame read returned EOF or timeout"
                    break

                # Validate frame dimensions and non-empty payload
                if frame.size == 0 or len(frame.shape) < 2 or frame.shape[0] < 16 or frame.shape[1] < 16:
                    self.corrupted_frames += 1
                    logger.warning(f"[{self.camera_id}] Rejected malformed/empty frame (shape={getattr(frame, 'shape', None)})")
                    continue

                now_mono = time.monotonic()
                now_wall = time.time()
                self.height, self.width = frame.shape[:2]
                self._record_frame_timing(now_wall, now_mono, (now_mono - grab_start_mono) * 1000.0)
                self._publish_latest_slot(frame=frame, raw_jpeg=None, capture_mono=now_mono)

                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                try:
                    self.frame_queue.put_nowait(frame)
                except queue.Full:
                    pass

                if self.frame_callback:
                    try:
                        self.frame_callback(frame)
                    except Exception as e:
                        logger.error(f"Error in frame callback: {e}")

                if file_delay > 0:
                    elapsed_read = time.monotonic() - grab_start_mono
                    rem = file_delay - elapsed_read
                    if rem > 0.002:
                        self._stop_event.wait(rem)

            cap.release()
            self.is_connected = False
            if self.running and not self._stop_event.is_set():
                self.reconnect_attempts += 1
                elapsed_down = time.time() - (self.last_frame_time or self.first_connect_attempt)
                self._state = "OFFLINE" if elapsed_down >= self.offline_threshold_sec else "STALLED"
                logger.info(f"[{self.camera_id}] Reconnecting after stream drop in {backoff:.1f}s...")
                self._stop_event.wait(backoff)
                backoff = min(self.max_backoff_sec, backoff * 2.0)

        self._close_active_http()
        self._state = "STOPPED"
        logger.info(f"[{self.camera_id}] Stream worker stopped.")

    def _decode_packet_locked_read(self) -> Tuple[Optional[np.ndarray], Optional[bytes], int, float]:
        with self._frame_lock:
            frame = self._latest_frame
            raw_jpeg = self._latest_raw_jpeg
            seq = self._latest_frame_seq
            decoded_seq = self._decoded_seq
            capture_mono = self._latest_capture_mono
            if seq > self._last_consumed_seq:
                self._last_consumed_seq = seq

        if frame is not None and decoded_seq == seq:
            return frame, raw_jpeg, seq, capture_mono

        if raw_jpeg is not None:
            arr = np.frombuffer(raw_jpeg, dtype=np.uint8)
            decoded = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if (
                decoded is None
                or decoded.size == 0
                or len(decoded.shape) < 2
                or decoded.shape[0] < 16
                or decoded.shape[1] < 16
            ):
                self.corrupted_frames += 1
                return None, raw_jpeg, seq, capture_mono
            with self._frame_lock:
                if self._latest_frame_seq == seq:
                    self._latest_frame = decoded
                    self._decoded_seq = seq
                self.height, self.width = decoded.shape[:2]
            return decoded, raw_jpeg, seq, capture_mono

        return frame, raw_jpeg, seq, capture_mono

    def get_latest_frame(self, copy: bool = False) -> Optional[np.ndarray]:
        """Returns the freshest decoded frame without blocking or building backlog."""
        frame, _, _, _ = self._decode_packet_locked_read()
        if frame is None:
            return None
        return frame.copy() if copy else frame

    def get_latest_frame_with_seq(self) -> Tuple[Optional[np.ndarray], int]:
        frame, _, seq, _ = self._decode_packet_locked_read()
        return frame, seq

    def get_latest_frame_packet(self) -> Tuple[Optional[np.ndarray], int, float, Optional[bytes]]:
        """Returns (decoded_bgr_frame, seq, capture_monotonic_ts, raw_jpeg_bytes)."""
        frame, raw_jpeg, seq, capture_mono = self._decode_packet_locked_read()
        return frame, seq, capture_mono, raw_jpeg

    def get_latest_raw_jpeg(self) -> Optional[bytes]:
        with self._frame_lock:
            return self._latest_raw_jpeg

    def wait_for_frame(self, timeout: float = 0.1) -> bool:
        fired = self._new_frame_event.wait(timeout=timeout)
        if fired:
            self._new_frame_event.clear()
        return fired

    def compute_health_status(self) -> str:
        if not self.running:
            return "STOPPED"
        if self.last_frame_time <= 0:
            down = time.time() - (self.first_connect_attempt or time.time())
            return "OFFLINE" if down >= self.offline_threshold_sec else "CONNECTING"
        age = time.time() - self.last_frame_time
        if age >= self.offline_threshold_sec:
            return "OFFLINE"
        if age >= self.stalled_threshold_sec or not self.is_connected:
            return "STALLED"
        return "LIVE"

    def get_status(self) -> Dict[str, Any]:
        health = self.compute_health_status()
        sec_since = round(time.time() - self.last_frame_time, 2) if self.last_frame_time > 0 else None
        frame_age_ms = round((time.monotonic() - self._latest_capture_mono) * 1000.0, 1) if self._latest_capture_mono > 0 else None
        return {
            "camera_id": self.camera_id,
            "stream_url": self.masked_url,
            "status": health,
            "is_connected": health == "LIVE",
            "fps": round(self.fps, 1),
            "latency_ms": self.latency_ms,
            "net_read_ms": self.net_read_ms,
            "first_frame_ms": self.first_frame_ms,
            "frame_age_ms": frame_age_ms,
            "resolution": f"{self.width}x{self.height}",
            "width": self.width,
            "height": self.height,
            "frames_received": self.frame_count,
            "dropped_frames": self.dropped_frames,
            "corrupted_frames": self.corrupted_frames,
            "reconnect_attempts": self.reconnect_attempts,
            "last_frame_at": self.last_frame_at,
            "seconds_since_last_frame": sec_since,
            "last_error": self.last_error
        }

    def stop(self):
        self.running = False
        self._stop_event.set()
        self._new_frame_event.set()
        if self.on_frame_event is not None:
            self.on_frame_event.set()
        self._close_active_http()


def probe_stream_availability(
    stream_url: str,
    timeout_seconds: float = 3.0,
    username: Optional[str] = None,
    password: Optional[str] = None
) -> Dict[str, Any]:
    """Tests whether a stream URL is reachable without launching a continuous thread."""
    res = grab_snapshot_jpeg(stream_url, timeout_seconds=timeout_seconds, username=username, password=password)
    return {
        "is_reachable": res["success"],
        "latency_ms": res["latency_ms"],
        "resolution": f"{res['width']}x{res['height']}" if res["success"] else None,
        "error": res["error"]
    }


def _grab_http_snapshot_fast(
    effective_url: str,
    timeout_seconds: float,
) -> Optional[Dict[str, Any]]:
    """Fast HTTP snapshot/MJPEG single-frame grabber avoiding slow FFmpeg startup."""
    start_time = time.time()
    parser = MjpegStreamParser()
    sess = requests.Session()
    try:
        adapter = _TcpNoDelayAdapter(pool_connections=1, pool_maxsize=1, max_retries=0)
        sess.mount("http://", adapter)
        sess.mount("https://", adapter)
        resp = sess.get(effective_url, stream=True, timeout=(min(2.5, timeout_seconds), timeout_seconds))
        if resp.status_code >= 400:
            return {
                "success": False,
                "jpeg_bytes": None,
                "width": 0,
                "height": 0,
                "latency_ms": round((time.time() - start_time) * 1000, 1),
                "error": f"HTTP {resp.status_code} from stream endpoint"
            }
        ctype = (resp.headers.get("Content-Type") or "").lower()
        deadline = start_time + max(1.0, float(timeout_seconds))
        if "image/jpeg" in ctype or "image/jpg" in ctype:
            raw = resp.content
            arr = np.frombuffer(raw, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is not None and frame.size > 0:
                h, w = frame.shape[:2]
                return {
                    "success": True,
                    "jpeg_bytes": raw,
                    "width": w,
                    "height": h,
                    "latency_ms": round((time.time() - start_time) * 1000, 1),
                    "error": None
                }
        else:
            te = (resp.headers.get("Transfer-Encoding") or "").lower()
            if "chunked" in te or not hasattr(resp.raw, "read1"):
                chunk_iter = resp.iter_content(chunk_size=4096)
            else:
                def _raw_iter():
                    while True:
                        c = resp.raw.read1(32768)
                        if not c:
                            break
                        yield c
                chunk_iter = _raw_iter()
            for chunk in chunk_iter:
                if time.time() > deadline:
                    break
                if not chunk:
                    continue
                frames = parser.feed(chunk)
                if frames:
                    jpg = frames[-1]
                    arr = np.frombuffer(jpg, dtype=np.uint8)
                    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if frame is not None and frame.size > 0:
                        h, w = frame.shape[:2]
                        return {
                            "success": True,
                            "jpeg_bytes": jpg,
                            "width": w,
                            "height": h,
                            "latency_ms": round((time.time() - start_time) * 1000, 1),
                            "error": None
                        }
    except Exception:
        return None
    finally:
        try:
            sess.close()
        except Exception:
            pass
    return None


def grab_snapshot_jpeg(
    stream_url: str,
    timeout_seconds: float = 4.0,
    username: Optional[str] = None,
    password: Optional[str] = None
) -> Dict[str, Any]:
    """Opens stream briefly, grabs one frame, encodes to JPEG bytes, and closes cleanly."""
    start_time = time.time()
    if is_youtube_url(stream_url):
        yt_res = resolve_youtube_stream_url(stream_url, timeout_seconds=max(8.0, float(timeout_seconds)))
        if not yt_res["success"]:
            return {
                "success": False,
                "jpeg_bytes": None,
                "width": 0,
                "height": 0,
                "latency_ms": round((time.time() - start_time) * 1000, 1),
                "error": yt_res["error"]
            }
        effective = yt_res["stream_url"]
    else:
        effective = _inject_credentials(stream_url, username, password)
        if effective.startswith(("http://", "https://")):
            fast = _grab_http_snapshot_fast(effective, timeout_seconds=timeout_seconds)
            if fast is not None:
                return fast

    cap_params = []
    if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
        cap_params.extend([cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, int(max(2000, timeout_seconds * 1000))])
    if hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
        cap_params.extend([cv2.CAP_PROP_READ_TIMEOUT_MSEC, int(max(2000, timeout_seconds * 1000))])
    if effective.startswith(("http://", "https://", "rtsp://", "rtsps://", "rtmp://")) and cap_params and hasattr(cv2, "CAP_FFMPEG"):
        try:
            cap = cv2.VideoCapture(effective, cv2.CAP_FFMPEG, cap_params)
        except Exception:
            cap = cv2.VideoCapture(effective)
    else:
        cap = cv2.VideoCapture(effective)
    if not cap.isOpened():
        return {
            "success": False,
            "jpeg_bytes": None,
            "width": 0,
            "height": 0,
            "latency_ms": round((time.time() - start_time) * 1000, 1),
            "error": "Failed to open video capture handle"
        }

    frame = None
    ret = False
    try:
        deadline = start_time + max(1.0, timeout_seconds)
        while time.time() < deadline:
            ret, frame = cap.read()
            if ret and frame is not None:
                break
            time.sleep(0.05)
    finally:
        cap.release()

    latency = round((time.time() - start_time) * 1000, 1)
    if ret and frame is not None:
        h, w = frame.shape[:2]
        ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        if ok:
            return {
                "success": True,
                "jpeg_bytes": buf.tobytes(),
                "width": w,
                "height": h,
                "latency_ms": latency,
                "error": None
            }
    return {
        "success": False,
        "jpeg_bytes": None,
        "width": 0,
        "height": 0,
        "latency_ms": latency,
        "error": "Capture opened but failed to read initial frame"
    }


def discover_tailscale_peers() -> Dict[str, Any]:
    """
    Discovers Tailscale peers and current 100.x.y.z Tailscale IPs via the local Tailscale CLI
    without hardcoding any IP address.
    """
    candidates = [
        shutil.which("tailscale"),
        r"C:\Program Files\Tailscale\tailscale.exe",
        r"C:\Program Files (x86)\Tailscale\tailscale.exe",
    ]
    ts_bin = next((c for c in candidates if c and os.path.exists(c)), None)
    if not ts_bin:
        return {
            "available": False,
            "selfIp": None,
            "peers": [],
            "note": "Tailscale CLI not found on this host. Ensure Tailscale is installed and running if streaming over 4G/5G."
        }

    try:
        proc = subprocess.run([ts_bin, "status", "--json"], capture_output=True, text=True, timeout=5)
        if proc.returncode != 0:
            return {
                "available": False,
                "selfIp": None,
                "peers": [],
                "note": proc.stderr.strip() or "Tailscale daemon is not connected."
            }
        data = json.loads(proc.stdout)
        backend_state = data.get("BackendState", "")
        if backend_state and backend_state != "Running":
            return {
                "available": False,
                "selfIp": None,
                "peers": [],
                "note": f"Tailscale on this laptop is not connected (state: {backend_state}). Open Tailscale from the system tray and log in with the same account as your phone."
            }
        self_ips = (data.get("Self") or {}).get("TailscaleIPs") or []
        peers = []
        for peer in (data.get("Peer") or {}).values():
            ips = peer.get("TailscaleIPs") or []
            ipv4 = next((ip for ip in ips if "." in ip), None)
            peers.append({
                "hostName": peer.get("HostName"),
                "dnsName": peer.get("DNSName"),
                "os": peer.get("OS"),
                "tailscaleIp": ipv4 or (ips[0] if ips else None),
                "online": bool(peer.get("Online", False))
            })
        return {
            "available": True,
            "selfIp": next((ip for ip in self_ips if "." in ip), self_ips[0] if self_ips else None),
            "peers": peers,
            "note": None
        }
    except Exception as exc:
        return {"available": False, "selfIp": None, "peers": [], "note": str(exc)}


def discover_ip_webcam_endpoints(
    host: str,
    port: int = 8080,
    username: Optional[str] = None,
    password: Optional[str] = None,
    timeout_seconds: float = 2.5
) -> Dict[str, Any]:
    """
    Probes candidate IP Webcam streaming endpoints on a given host:port (e.g. Tailscale IP)
    and verifies which endpoints return real decodable OpenCV video frames.
    """
    clean_host = (host or "").strip()
    if not clean_host:
        raise ValueError("Host IP or hostname is required")
    port_num = int(port)

    if is_youtube_url(clean_host):
        candidates = [("youtube_live", clean_host)]
        effective_timeout = max(12.0, float(timeout_seconds))
    elif clean_host.startswith(("http://", "https://", "rtsp://", "rtsps://", "rtmp://")):
        proto = "rtsps" if clean_host.startswith("rtsps://") else ("rtsp" if clean_host.startswith("rtsp://") else "mjpeg")
        candidates = [(proto, clean_host)]
        effective_timeout = float(timeout_seconds)
    elif port_num in (4444, 8554):
        candidates = [
            ("mjpeg", f"https://{clean_host}:{port_num}/video/mjpeg"),
            ("rtsps", f"rtsps://{clean_host}:8554/live"),
            ("rtsp", f"rtsp://{clean_host}:8554/live"),
            ("mjpeg", f"http://{clean_host}:{port_num}/video"),
        ]
        effective_timeout = float(timeout_seconds)
    else:
        candidates = [
            ("mjpeg", f"http://{clean_host}:{port_num}/video"),
            ("mjpeg", f"http://{clean_host}:{port_num}/videofeed"),
            ("mjpeg", f"http://{clean_host}:{port_num}/mjpegfeed"),
            ("http_snapshot", f"http://{clean_host}:{port_num}/shot.jpg"),
            ("mjpeg", f"https://{clean_host}:4444/video/mjpeg"),
            ("rtsps", f"rtsps://{clean_host}:8554/live"),
            ("rtsp", f"rtsp://{clean_host}:{port_num}/h264_ulaw.sdp"),
            ("rtsp", f"rtsp://{clean_host}:{port_num}/h264_pcm.sdp"),
        ]
        effective_timeout = float(timeout_seconds)

    from concurrent.futures import ThreadPoolExecutor

    def _is_tcp_port_open(target_host: str, target_port: int, timeout_s: float = 1.5) -> bool:
        try:
            with socket.create_connection((target_host, target_port), timeout=timeout_s):
                return True
        except Exception:
            return False

    # Fast TCP pre-check per unique port so unreachable phones fail in ~1.5s instead of 20s+
    port_cache: Dict[Tuple[str, int], bool] = {}
    if not clean_host.startswith(("http://", "https://", "rtsp://", "rtsps://", "rtmp://")) and not is_youtube_url(clean_host):
        unique_ports = {port_num}
        for _, u in candidates:
            try:
                parsed_u = urllib.parse.urlsplit(u)
                if parsed_u.port:
                    unique_ports.add(int(parsed_u.port))
            except Exception:
                pass
        with ThreadPoolExecutor(max_workers=len(unique_ports)) as ppool:
            port_results = list(ppool.map(lambda p: (p, _is_tcp_port_open(clean_host, p, 1.5)), unique_ports))
            for p, ok in port_results:
                port_cache[(clean_host, p)] = ok

    def _probe_one(item):
        proto, url = item
        try:
            parsed_u = urllib.parse.urlsplit(url)
            u_port = parsed_u.port or (443 if parsed_u.scheme == "https" else (8554 if parsed_u.scheme in ("rtsp", "rtsps") else 80))
            if (clean_host, int(u_port)) in port_cache and not port_cache[(clean_host, int(u_port))]:
                return {
                    "protocol": proto,
                    "url": url,
                    "reachable": False,
                    "latencyMs": None,
                    "resolution": None,
                    "error": f"Port {u_port} on {clean_host} is not reachable (start IP Webcam server on phone)"
                }
        except Exception:
            pass
        probe = probe_stream_availability(url, timeout_seconds=effective_timeout, username=username, password=password)
        return {
            "protocol": proto,
            "url": url,
            "reachable": probe["is_reachable"],
            "latencyMs": probe["latency_ms"],
            "resolution": probe.get("resolution"),
            "error": probe.get("error")
        }

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(candidates)))) as pool:
        results: List[Dict[str, Any]] = list(pool.map(_probe_one, candidates))

    recommended = next((entry for entry in results if entry["reachable"]), None)

    return {
        "host": clean_host,
        "port": port_num,
        "reachable": recommended is not None,
        "recommendedUrl": recommended["url"] if recommended else None,
        "recommendedProtocol": recommended["protocol"] if recommended else None,
        "endpoints": results
    }


def _load_dotenv_into_env(dotenv_path: Optional[str] = None):
    """Lightweight .env loader for standalone Python AI Engine runs (never overwrites existing env vars)."""
    if dotenv_path is None:
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        dotenv_path = os.path.join(repo_root, ".env")
    if not os.path.exists(dotenv_path):
        return
    try:
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass


def load_env_camera_configs() -> List[Dict[str, Any]]:
    """
    Reads CAMERA_* (and CAMERA_2_* .. CAMERA_8_*) camera definitions from environment variables.
    Never logs passwords or credentials.
    """
    _load_dotenv_into_env()
    configs: List[Dict[str, Any]] = []

    prefixes = ["CAMERA"] + [f"CAMERA_{i}" for i in range(2, 9)]
    for idx, pfx in enumerate(prefixes):
        host = os.getenv(f"{pfx}_HOST", "").strip()
        explicit_url = os.getenv(f"{pfx}_URL", "").strip()
        if not host and not explicit_url:
            continue

        cam_id = os.getenv(f"{pfx}_ID", f"CAM_0{idx + 1}").strip()
        cam_name = os.getenv(f"{pfx}_NAME", f"Road_{idx + 1}").strip()
        port = int(os.getenv(f"{pfx}_PORT", "8080").strip() or "8080")
        stream_path = os.getenv(f"{pfx}_STREAM_PATH", "/video").strip()
        if stream_path and not stream_path.startswith("/"):
            stream_path = "/" + stream_path
        proto = os.getenv(f"{pfx}_PROTOCOL", "mjpeg").strip().lower()

        if explicit_url:
            url = explicit_url
        elif proto == "rtsp":
            url = f"rtsp://{host}:{port}{stream_path}"
        else:
            url = f"http://{host}:{port}{stream_path}"

        configs.append({
            "streamId": cam_id,
            "name": cam_name,
            "roadName": cam_name,
            "roadId": os.getenv(f"{pfx}_ROAD_ID", f"ROAD_{cam_id}").strip(),
            "junctionId": os.getenv(f"{pfx}_JUNCTION_ID", "JUNC001").strip() or None,
            "approach": os.getenv(f"{pfx}_APPROACH", "NORTH" if idx == 0 else f"APP_{idx + 1}").strip().upper(),
            "url": url,
            "protocol": proto,
            "username": os.getenv(f"{pfx}_USERNAME", "").strip() or None,
            "password": os.getenv(f"{pfx}_PASSWORD", "").strip() or None,
            "autoStart": os.getenv(f"{pfx}_AUTO_START", "false").strip().lower() == "true",
            "fromEnv": True
        })

    return configs
