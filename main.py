"""Posture Guard — Desktop GUI.

Usage:
    python main.py
"""
import io
import logging
import threading
import time
import tkinter as tk

import cv2
from PIL import Image

from config import load as load_config, save as save_config, MODEL_PATH
from camera import Camera
from pose_detector import PoseDetector
from posture_analyzer import PostureAnalyzer
from alert_manager import AlertManager

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("posture-guard")


# ── Camera worker thread ─────────────────────────────────────────────────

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


# ── GUI ──────────────────────────────────────────────────────────────────

class PostureGuardApp:
    def __init__(self):
        self.cfg = load_config()
        self.worker = None
        self._preview_photo = None
        self._prev_count = -1

        self.window = tk.Tk()
        self.window.title("Posture Guard")
        self.window.geometry("900x620")
        self.window.minsize(780, 520)

        self.sound_var = tk.BooleanVar(value=self.cfg["sound_enabled"])
        self.notify_var = tk.BooleanVar(value=self.cfg["notification_enabled"])
        self.fwd_head_var = tk.DoubleVar(value=self.cfg["forward_head_threshold"])
        self.hunch_var = tk.DoubleVar(value=self.cfg["hunchback_threshold"])
        self.cooldown_var = tk.DoubleVar(value=self.cfg["alert_cooldown"])
        self.frames_var = tk.IntVar(value=self.cfg["bad_posture_frames"])

        self._build_ui()
        self._poll_worker()
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        self._status_bar = tk.Label(self.window, text="Ready",
                                    relief="sunken", anchor="w")
        self._status_bar.pack(side="bottom", fill="x")

        top = tk.Frame(self.window)
        top.pack(side="top", fill="both", expand=True, padx=6, pady=6)

        # ── LEFT: Preview (single Canvas for both text and image) ──
        left = tk.LabelFrame(top, text="Camera Preview")
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))

        self._preview = tk.Canvas(left, bg="black", highlightthickness=0)
        self._preview.pack(fill="both", expand=True)
        self._draw_placeholder()

        # ── RIGHT: Controls ──
        right = tk.Frame(top, width=280)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        sf = tk.LabelFrame(right, text="Status")
        sf.pack(fill="x", pady=(0, 4))
        sr = tk.Frame(sf)
        sr.pack(fill="x")
        self._dot = tk.Canvas(sr, width=18, height=18, highlightthickness=0)
        self._dot.pack(side="left", padx=(4, 6))
        self._dot_oval = self._dot.create_oval(2, 2, 16, 16, fill="gray", outline="")
        self._status_lbl = tk.Label(sr, text="Ready", font=("", 11, "bold"))
        self._status_lbl.pack(side="left")

        mf = tk.LabelFrame(right, text="Metrics")
        mf.pack(fill="x", pady=(0, 4))
        self._neck_lbl = tk.Label(mf, text=" Head Forward:  --", anchor="w")
        self._neck_lbl.pack(fill="x", pady=1)
        self._spine_lbl = tk.Label(mf, text=" Spine Lean:     --", anchor="w")
        self._spine_lbl.pack(fill="x", pady=1)
        self._tilt_lbl = tk.Label(mf, text=" Shoulder Tilt:   --", anchor="w")
        self._tilt_lbl.pack(fill="x", pady=1)
        self._bad_lbl = tk.Label(mf, text=" Bad Frames:      0", anchor="w")
        self._bad_lbl.pack(fill="x", pady=1)
        self._fps_lbl = tk.Label(mf, text=" Frames:           0", anchor="w")
        self._fps_lbl.pack(fill="x", pady=1)
        self._diag_lbl = tk.Label(mf, text=" Detect:           --", anchor="w")
        self._diag_lbl.pack(fill="x", pady=1)

        cf = tk.LabelFrame(right, text="Controls")
        cf.pack(fill="x", pady=(0, 4))
        self._start_btn = tk.Button(cf, text="Start Monitor",
                                    command=self._toggle_monitor,
                                    bg="#4CAF50", fg="white",
                                    font=("", 10, "bold"), cursor="hand2")
        self._start_btn.pack(fill="x", pady=(0, 6), ipady=4)
        self._sound_cb = tk.Checkbutton(cf, text=" Sound alert",
                                        variable=self.sound_var, anchor="w")
        self._sound_cb.pack(fill="x")
        self._notify_cb = tk.Checkbutton(cf, text=" System notification",
                                         variable=self.notify_var, anchor="w")
        self._notify_cb.pack(fill="x")

        tf = tk.LabelFrame(right, text="Thresholds")
        tf.pack(fill="x", pady=(0, 4))

        def _slider(parent, label, var, lo, hi):
            row = tk.Frame(parent)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, width=15, anchor="w").pack(side="left")
            tk.Scale(row, from_=lo, to=hi, variable=var,
                     orient="horizontal", length=115,
                     showvalue=False, highlightthickness=0
                     ).pack(side="left", padx=2)
            tk.Label(row, textvariable=var, width=3).pack(side="left")

        _slider(tf, "Head Fwd",  self.fwd_head_var,   5, 40)
        _slider(tf, "Hunchback", self.hunch_var,      5, 40)
        _slider(tf, "Cooldown",  self.cooldown_var,    1, 60)
        _slider(tf, "Frames",    self.frames_var,      3, 60)

        br = tk.Frame(right)
        br.pack(fill="x")
        self._pause_btn = tk.Button(br, text="Pause",
                                    command=self._toggle_pause,
                                    state="disabled", cursor="hand2")
        self._pause_btn.pack(side="left", padx=(0, 4))
        tk.Button(br, text="Advanced", command=self._open_advanced,
                  cursor="hand2").pack(side="left")

    # ── Preview: single Canvas for both placeholder and camera ────────────

    def _draw_placeholder(self):
        self._preview.delete("all")
        cw = self._preview.winfo_width() or 520
        ch = self._preview.winfo_height() or 370
        self._preview.create_text(cw // 2, ch // 2,
                                  text="Press Start to begin",
                                  fill="#888888", font=("", 12), anchor="center")

    def _draw_frame(self, pil):
        """Display PIL image on the preview Canvas."""
        try:
            cw = self._preview.winfo_width() or 520
            ch = self._preview.winfo_height() or 370
            r = min(cw / pil.width, ch / pil.height, 1.0)
            if r < 1.0:
                sw, sh = int(pil.width * r), int(pil.height * r)
                pil = pil.resize((sw, sh), Image.LANCZOS)

            buf = io.BytesIO()
            pil.save(buf, format="PPM")
            self._preview_photo = tk.PhotoImage(data=buf.getvalue())

            self._preview.delete("all")
            self._preview.create_image(cw // 2, ch // 2,
                                       image=self._preview_photo,
                                       anchor="center")
        except Exception as e:
            log.error("Draw: %s", e)

    # ── Poll worker ──────────────────────────────────────────────────────

    def _poll_worker(self):
        if self.worker is not None:
            if self.worker.error:
                log.error("Worker: %s", self.worker.error)
                self._status_bar.config(text=f"Error: {self.worker.error}")
                self._status_lbl.config(text="Error")
                self._dot.itemconfig(self._dot_oval, fill="red")
                self._stop_monitor()
                self.window.after(50, self._poll_worker)
                return

            if not self.worker.started:
                self.window.after(50, self._poll_worker)
                return

            pil, posture, fc, detect_ok, detect_ms = self.worker.get_frame()

            if pil is not None:
                if fc != self._prev_count:
                    self._prev_count = fc
                    log.info("Frame %d (%dx%d)", fc, pil.width, pil.height)
                    self._fps_lbl.config(text=f" Frames:           {fc}")
                    self._diag_lbl.config(
                        text=f" Detect:           {detect_ms:.0f}ms"
                             + (" OK" if detect_ok else " --"))
                self._draw_frame(pil)

            if posture is not None:
                if posture.is_good:
                    self._dot.itemconfig(self._dot_oval, fill="green")
                    self._status_lbl.config(text="Good Posture")
                else:
                    self._dot.itemconfig(self._dot_oval, fill="red")
                    self._status_lbl.config(text="Bad Posture")
                self._neck_lbl.config(
                    text=f" Head Forward:  {posture.forward_head_deg:.0f}°"
                    + ("  !" if posture.has_forward_head else ""))
                self._spine_lbl.config(
                    text=f" Spine Lean:     {posture.spine_angle_deg:.0f}°"
                    + ("  !" if posture.has_hunchback else ""))
                self._tilt_lbl.config(
                    text=f" Shoulder Tilt:   {posture.shoulder_tilt_deg:.0f}°")
                self._bad_lbl.config(
                    text=f" Bad Frames:      {self.worker.bad_count}")

        self.window.after(50, self._poll_worker)

    # ── Actions ───────────────────────────────────────────────────────────

    def _toggle_monitor(self):
        cfg = {**self.cfg,
               "sound_enabled": bool(self.sound_var.get()),
               "notification_enabled": bool(self.notify_var.get()),
               "forward_head_threshold": self.fwd_head_var.get(),
               "hunchback_threshold": self.hunch_var.get(),
               "alert_cooldown": self.cooldown_var.get(),
               "bad_posture_frames": self.frames_var.get()}
        save_config(cfg)
        self.cfg = cfg
        if self.worker is None:
            self._start_monitor()
        else:
            self._stop_monitor()

    def _start_monitor(self):
        self._prev_count = -1
        self.worker = CameraWorker(self.cfg)
        if self.worker.error:
            self._status_bar.config(text=f"Init: {self.worker.error}")
            self.worker = None
            return
        self.worker.start()
        self._start_btn.config(text="Stop Monitor", bg="#F44336")
        self._pause_btn.config(state="normal")
        self._status_bar.config(text="Monitoring...")
        self._dot.itemconfig(self._dot_oval, fill="orange")
        self._status_lbl.config(text="Starting...")
        log.info("Started")

    def _stop_monitor(self):
        if self.worker:
            self.worker.stop()
            self.worker = None
        self._start_btn.config(text="Start Monitor", bg="#4CAF50")
        self._pause_btn.config(text="Pause", state="disabled")
        self._preview_photo = None
        self._draw_placeholder()
        self._dot.itemconfig(self._dot_oval, fill="gray")
        self._status_lbl.config(text="Ready")
        self._status_bar.config(text="Stopped")
        self._neck_lbl.config(text=" Head Forward:  --")
        self._spine_lbl.config(text=" Spine Lean:     --")
        self._tilt_lbl.config(text=" Shoulder Tilt:   --")
        self._bad_lbl.config(text=" Bad Frames:      0")
        self._fps_lbl.config(text=" Frames:           0")
        self._diag_lbl.config(text=" Detect:           --")
        log.info("Stopped")

    def _toggle_pause(self):
        if self.worker is None:
            return
        self.worker.toggle_pause()
        p = self.worker.paused
        self._pause_btn.config(text="Resume" if p else "Pause")
        self._status_bar.config(text="Paused" if p else "Monitoring...")
        self._dot.itemconfig(self._dot_oval, fill="orange" if p else "green")
        self._status_lbl.config(text="Paused" if p else "Good Posture")

    def _open_advanced(self):
        win = tk.Toplevel(self.window)
        win.title("Advanced")
        win.geometry("300x200")
        win.resizable(False, False)

        tk.Label(win, text="Camera device ID:").pack(anchor="w",
                                                     padx=12, pady=(12, 0))
        cam_var = tk.IntVar(value=self.cfg.get("camera_id", 0))
        tk.Entry(win, textvariable=cam_var, width=6).pack(anchor="w", padx=12)

        tk.Label(win, text="Detection confidence:").pack(anchor="w",
                                                         padx=12, pady=(10, 0))
        conf_var = tk.DoubleVar(value=self.cfg.get("detection_confidence", 0.5))
        tk.Scale(win, from_=0.3, to=0.9, variable=conf_var,
                 orient="horizontal", length=180,
                 highlightthickness=0).pack(anchor="w", padx=12)

        status = f"Frames: {self._prev_count}" if self.worker else "Worker: idle"
        tk.Label(win, text=status, fg="gray", font=("", 8)).pack(
            anchor="w", padx=12, pady=(8, 0))

        def save():
            try:
                self.cfg["camera_id"] = int(cam_var.get())
            except ValueError:
                self.cfg["camera_id"] = 0
            self.cfg["detection_confidence"] = conf_var.get()
            save_config(self._read_controls())
            win.destroy()

        tk.Button(win, text="Save", command=save,
                  bg="#4CAF50", fg="white", padx=16,
                  cursor="hand2").pack(pady=12)

    def _read_controls(self):
        return {**self.cfg,
                "sound_enabled": bool(self.sound_var.get()),
                "notification_enabled": bool(self.notify_var.get()),
                "forward_head_threshold": self.fwd_head_var.get(),
                "hunchback_threshold": self.hunch_var.get(),
                "alert_cooldown": self.cooldown_var.get(),
                "bad_posture_frames": self.frames_var.get()}

    def _on_close(self):
        self._stop_monitor()
        self.window.destroy()

    def run(self):
        self.window.mainloop()


def main():
    if not MODEL_PATH.exists():
        log.error("Model not found: %s", MODEL_PATH)
        print("Download: curl -Lo", MODEL_PATH,
              "https://storage.googleapis.com/mediapipe-models/"
              "pose_landmarker/pose_landmarker_lite/float16/latest/"
              "pose_landmarker_lite.task")
        return
    PostureGuardApp().run()


if __name__ == "__main__":
    main()
