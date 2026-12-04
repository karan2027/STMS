"""
Automated Tests for Ultra-Low-Latency Live CCTV Streaming Pipeline:
1. MjpegStreamParser: incremental chunk parsing, partial SOI/EOI boundaries, bursts, malformed frame rejection
2. Latest-frame-first buffer & outdated-frame dropping in MobileStreamWorker
3. HTTP read timeout handling & LIVE -> STALLED -> OFFLINE stale-frame status transitions
4. Automatic reconnection after MJPEG server drop & restart
5. Worker cleanup & duplicate-worker prevention in MultiStreamManager
6. Slow AI inference drops old frames and preserves low frame age without queue growth
"""

import os
import sys
import cv2
import time
import threading
import numpy as np
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AI_DIR = os.path.dirname(os.path.abspath(__file__))
if AI_DIR not in sys.path:
    sys.path.insert(0, AI_DIR)

from video.mobile_stream_ingest import MjpegStreamParser, MobileStreamWorker
from video.multi_stream_manager import MultiStreamManager


def make_test_jpeg(label: str, width: int = 320, height: int = 240, color=(40, 120, 200)) -> bytes:
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:] = color
    cv2.putText(img, label, (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
    assert ok
    return buf.tobytes()


class MockMjpegServer:
    def __init__(self, fps: float = 20.0, hang_after_frames: int = 0):
        self.fps = fps
        self.hang_after_frames = hang_after_frames
        self.latest_label = "F0"
        self.stop_flag = False
        self.server = None
        self.thread = None
        self.port = None
        self.connections = 0

    def start(self):
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def do_GET(self):
                parent.connections += 1
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                idx = 0
                delay = 1.0 / max(1.0, parent.fps)
                try:
                    while not parent.stop_flag:
                        idx += 1
                        if parent.hang_after_frames > 0 and idx > parent.hang_after_frames:
                            time.sleep(0.2)
                            continue
                        jpg = make_test_jpeg(f"{parent.latest_label}_{idx}")
                        header = (
                            b"--frame\r\n"
                            b"Content-Type: image/jpeg\r\n"
                            b"Content-Length: " + str(len(jpg)).encode() + b"\r\n\r\n"
                        )
                        self.wfile.write(header + jpg + b"\r\n")
                        self.wfile.flush()
                        time.sleep(delay)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/video"

    def stop(self):
        self.stop_flag = True
        if self.server:
            self.server.shutdown()
            self.server.server_close()


class DummyDetector:
    def __init__(self, infer_delay_sec: float = 0.0):
        self.infer_delay_sec = infer_delay_sec
        self.model = self
        self.names = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

    def get_capabilities(self):
        return {"emergencyClassesSupported": False, "emergencyLimitation": "Test model"}

    def predict(self, *args, **kwargs):
        return []

    def track(self, *args, **kwargs):
        if self.infer_delay_sec > 0:
            time.sleep(self.infer_delay_sec)
        return []


def run_tests():
    passed = 0
    failed = 0

    def test(name, fn):
        nonlocal passed, failed
        try:
            print(f"TEST: {name}...", end=" ")
            fn()
            print("PASS")
            passed += 1
        except Exception as exc:
            print(f"FAIL ({exc})")
            failed += 1

    # 1. MjpegStreamParser incremental & malformed handling
    def test_mjpeg_parser():
        parser = MjpegStreamParser(max_buffer_bytes=50000, min_jpeg_bytes=128)
        j1 = make_test_jpeg("A")
        j2 = make_test_jpeg("B")
        payload = (
            b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + j1 + b"\r\n"
            + b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + j2 + b"\r\n"
        )
        # Split across irregular chunk sizes including SOI/EOI boundary splits
        out = []
        for i in range(0, len(payload), 73):
            out.extend(parser.feed(payload[i : i + 73]))
        assert len(out) == 2, f"Expected 2 frames, got {len(out)}"
        assert out[0] == j1 and out[1] == j2

        # Tiny corrupted frame between SOI and EOI
        bad = b"\xff\xd8\x00\x01\xff\xd9"
        assert parser.feed(bad) == []
        assert parser.corrupted_frames >= 1

        # Unterminated large junk resets cleanly
        parser.feed(b"\xff\xd8" + b"x" * 60000)
        assert len(parser._buf) == 0
        assert parser.corrupted_frames >= 2

    test("MjpegStreamParser incremental split & malformed payload handling", test_mjpeg_parser)

    # 2. Latest-frame-first slot drops outdated frames
    def test_latest_frame_drops_old():
        w = MobileStreamWorker("http://127.0.0.1:1/video", camera_id="SLOT_TEST")
        j1 = make_test_jpeg("OLD1")
        j2 = make_test_jpeg("OLD2")
        j3 = make_test_jpeg("NEW3")
        w._publish_latest_slot(frame=None, raw_jpeg=j1, capture_mono=time.monotonic(), burst_dropped=0)
        w._publish_latest_slot(frame=None, raw_jpeg=j2, capture_mono=time.monotonic(), burst_dropped=2)
        w._publish_latest_slot(frame=None, raw_jpeg=j3, capture_mono=time.monotonic(), burst_dropped=0)
        assert w.dropped_frames == 4, f"Expected 4 dropped frames, got {w.dropped_frames}"
        frame, seq, cap_mono, raw = w.get_latest_frame_packet()
        assert raw == j3 and frame is not None and seq == 3 and cap_mono > 0

    test("MobileStreamWorker latest-frame slot discards outdated frames", test_latest_frame_drops_old)

    # 3. HTTP timeout + STALLED -> OFFLINE status transitions
    def test_timeout_and_stale_transitions():
        srv = MockMjpegServer(fps=20.0, hang_after_frames=2)
        srv.start()
        w = MobileStreamWorker(
            srv.url,
            camera_id="HANG_TEST",
            reconnect_interval_sec=0.5,
            max_backoff_sec=1.0,
            stalled_threshold_sec=0.5,
            offline_threshold_sec=1.2,
            connect_timeout_sec=1.0,
            read_timeout_sec=0.7,
        )
        try:
            w.start()
            deadline = time.time() + 4.0
            saw_live = False
            saw_stalled_or_offline = False
            while time.time() < deadline:
                st = w.compute_health_status()
                if st == "LIVE":
                    saw_live = True
                if saw_live and st in ("STALLED", "OFFLINE"):
                    saw_stalled_or_offline = True
                    if w.reconnect_attempts >= 1:
                        break
                time.sleep(0.1)
            assert saw_live, "Never entered LIVE state"
            assert saw_stalled_or_offline, f"Did not transition to STALLED/OFFLINE after hang (state={w.compute_health_status()})"
            assert w.reconnect_attempts >= 1, "Expected read timeout to trigger reconnect attempt"
        finally:
            w.stop()
            w.join(timeout=2.0)
            srv.stop()

    test("HTTP read timeout & LIVE -> STALLED/OFFLINE stale-frame detection", test_timeout_and_stale_transitions)

    # 4. Automatic reconnection when camera server restarts
    def test_auto_reconnect():
        srv1 = MockMjpegServer(fps=15.0)
        srv1.start()
        port = srv1.port
        w = MobileStreamWorker(
            srv1.url,
            camera_id="RECON_TEST",
            reconnect_interval_sec=0.5,
            max_backoff_sec=1.0,
            stalled_threshold_sec=1.0,
            offline_threshold_sec=5.0,
            connect_timeout_sec=1.0,
            read_timeout_sec=1.5,
        )
        srv2 = None
        try:
            w.start()
            deadline = time.time() + 4.0
            while time.time() < deadline and w.frame_count < 3:
                time.sleep(0.05)
            assert w.frame_count >= 3, "Initial frames did not arrive"
            before_count = w.frame_count

            # Stop server and verify drop detection
            srv1.stop()
            time.sleep(0.8)

            # Restart new server on the exact same port
            class FixedPortServer(MockMjpegServer):
                def start(self_inner):
                    parent = self_inner
                    class Handler(BaseHTTPRequestHandler):
                        def log_message(self, fmt, *a): pass
                        def do_GET(self):
                            self.send_response(200)
                            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                            self.end_headers()
                            idx = 0
                            try:
                                while not parent.stop_flag:
                                    idx += 1
                                    jpg = make_test_jpeg(f"REC_{idx}")
                                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                                    self.wfile.flush()
                                    time.sleep(0.06)
                            except OSError:
                                pass
                    self_inner.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
                    self_inner.port = port
                    self_inner.thread = threading.Thread(target=self_inner.server.serve_forever, daemon=True)
                    self_inner.thread.start()

            srv2 = FixedPortServer(fps=15.0)
            srv2.start()
            deadline = time.time() + 5.0
            while time.time() < deadline and w.frame_count <= before_count + 2:
                time.sleep(0.05)
            assert w.frame_count > before_count + 2, f"Did not auto-reconnect (before={before_count}, after={w.frame_count})"
            assert w.compute_health_status() == "LIVE"
        finally:
            w.stop()
            w.join(timeout=2.0)
            if srv2:
                srv2.stop()

    test("Automatic reconnection after server drop & restart", test_auto_reconnect)

    # 5. Duplicate-worker prevention, cleanup, and slow AI dropping in MultiStreamManager
    def test_manager_slow_ai_and_dedup():
        srv = MockMjpegServer(fps=25.0)
        srv.start()
        cfg_path = os.path.join(AI_DIR, "config", "config.yaml")
        mgr = MultiStreamManager(
            config_path=cfg_path,
            sync_with_backend=False,
            detector=DummyDetector(infer_delay_sec=0.22),
        )
        try:
            mgr.add_stream({
                "streamId": "SLOW_CAM",
                "name": "Moto G32 Slow AI Test",
                "protocol": "mjpeg",
                "url": srv.url,
                "roadName": "Test Road",
                "junctionId": "JUNC001",
                "approach": "NORTH",
                "autoStart": True,
            })
            # Calling start_stream repeatedly must NOT spawn duplicate live workers
            w1 = mgr.workers["SLOW_CAM"]
            mgr.start_stream("SLOW_CAM")
            mgr.start_stream("SLOW_CAM")
            w2 = mgr.workers["SLOW_CAM"]
            assert w1 is w2, "Duplicate worker created on repeated start_stream"

            time.sleep(2.0)
            st = mgr.get_stream_status("SLOW_CAM")
            metrics = st["metrics"]
            assert st["health"]["status"] == "LIVE"
            assert st["health"]["frames_received"] >= 20
            assert metrics["droppedFrames"] > 0, "Expected slow AI to drop outdated frames"
            assert metrics["frameAgeMs"] is not None and metrics["frameAgeMs"] < 1000.0, f"Queue lag grew too high: {metrics['frameAgeMs']}"
            assert mgr.get_annotated_jpeg("SLOW_CAM") is not None

            mgr.stop_stream("SLOW_CAM")
            assert not w2.is_alive(), "Worker thread remained alive after stop_stream"
        finally:
            mgr.stop()
            srv.stop()

    test("Duplicate-worker prevention, cleanup & slow-AI latest-frame-first", test_manager_slow_ai_and_dedup)

    print(f"\nTOTAL: {passed + failed} | PASSED: {passed} | FAILED: {failed}")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
