"""Camera processing worker thread."""
import logging
import threading
import time

import cv2
from PIL import Image

from .camera import Camera
from .config import MODEL_PATH
from .pose_detector import PoseDetector
from .posture_analyzer import PostureAnalyzer
from .alert_manager import AlertManager

log = logging.getLogger("posture-guard")


class CameraWorker(threading.Thread):
    def __init__(self, cfg):
        super().__init__(daemon=True)
        self._lock = threading.Lock()
        self._running = True
        self._paused = False
        self._cfg = cfg
        self._error = None
        self._has_started = False

        self.frame_pil = None
        self.posture = None
        self.bad_count = 0
        self.frame_count = 0
        self.detect_ok = False
        self.detect_ms = 0

        self.alert_mgr = AlertManager(
            cfg["sound_enabled"], cfg["notification_enabled"],
            cfg["alert_cooldown"],
        )

        try:
            self.cam = Camera(cfg["camera_id"])
            self.cam.open()
            self.det = PoseDetector(
                str(MODEL_PATH), cfg["detection_confidence"],
                cfg["tracking_confidence"],
            )
            self.ana = PostureAnalyzer(
                cfg["forward_head_threshold"], cfg["hunchback_threshold"],
            )
        except Exception as e:
            self._error = str(e)
            self._running = False

    def stop(self):
        self._running = False

    def toggle_pause(self):
        self._paused = not self._paused

    @property
    def paused(self):
        return self._paused

    @property
    def error(self):
        return self._error

    @property
    def started(self):
        return self._has_started

    def run(self):
        try:
            self._run_loop()
        except Exception as e:
            self._error = str(e)
            log.error("Worker crash: %s", e)
        finally:
            try:
                self.cam.release()
                self.det.close()
            except Exception:
                pass

    def _run_loop(self):
        threshold = self._cfg["bad_posture_frames"]
        frame_n = 0
        self._has_started = True
        log.info("Worker: loop started")

        while self._running:
            if self._paused:
                time.sleep(0.1)
                continue

            frame = self.cam.read()
            if frame is None:
                time.sleep(0.05)
                continue

            frame_n += 1
            h, w = frame.shape[:2]

            if frame_n % 2 == 1:
                t0 = time.time()
                mp_result = self.det.detect(frame)
                landmarks = self.det.get_landmarks(mp_result)
                self.det.draw_landmarks(frame, mp_result)
                ms = (time.time() - t0) * 1000
                self.detect_ok = landmarks is not None
                self.detect_ms = ms
            else:
                landmarks = None

            posture = self.ana.analyze(landmarks)

            if posture.is_good:
                self.bad_count = 0
            else:
                self.bad_count += 1
                if self.bad_count >= threshold:
                    self.alert_mgr.alert()
                    self.bad_count = 0

            color = (0, 255, 0) if posture.is_good else (0, 0, 255)
            msg = posture.messages[0] if posture.messages else ""
            cv2.putText(frame, msg, (16, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            cv2.putText(frame, f"Detect: {self.detect_ms:.0f}ms",
                        (16, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        (180, 180, 180), 1)

            if self.bad_count > 0:
                ratio = min(self.bad_count / threshold, 1.0)
                bc = (0, int(255 * (1 - ratio)), int(255 * ratio))
                cv2.rectangle(frame, (w - 180, 16),
                              (w - 180 + int(160 * ratio), 26), bc, -1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            with self._lock:
                self.frame_pil = Image.fromarray(rgb)
                self.posture = posture
                self.frame_count += 1

    def get_frame(self):
        with self._lock:
            return (self.frame_pil, self.posture, self.frame_count,
                    self.detect_ok, self.detect_ms)
