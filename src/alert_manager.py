"""Cross-platform audio and notification alerts."""
import io
import math
import platform
import struct
import subprocess
import tempfile
import time
import wave
from pathlib import Path


def _make_beep(duration=0.15, freq=880, rate=22050):
    samples = []
    for i in range(int(rate * duration)):
        t = i / rate
        env = 1.0 - (i / (rate * duration))
        s = int(32767 * env * math.sin(2 * math.pi * freq * t))
        samples.append(s)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        for s in samples:
            buf.write(struct.pack("<h", s))
    return buf.getvalue()


_BEEP = _make_beep()
_SYSTEM = platform.system()


class AlertManager:
    def __init__(self, sound=True, notification=True, cooldown=8.0):
        self.sound_enabled = sound
        self.notification_enabled = notification
        self.cooldown = cooldown
        self._last = 0.0

    def can_alert(self):
        return time.time() - self._last >= self.cooldown

    def alert(self):
        if not self.can_alert():
            return
        self._last = time.time()
        if self.sound_enabled:
            self._play_sound()
        if self.notification_enabled:
            self._notify()

    def _play_sound(self):
        try:
            if _SYSTEM == "Darwin":
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    f.write(_BEEP)
                    p = f.name
                subprocess.run(["afplay", p], check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                Path(p).unlink(missing_ok=True)
            elif _SYSTEM == "Windows":
                import winsound
                winsound.Beep(880, 150)
            else:
                print("\a", end="", flush=True)
        except Exception:
            print("\a", end="", flush=True)

    def _notify(self):
        title, msg = "Posture Guard", "Bad posture detected — straighten up!"
        try:
            if _SYSTEM == "Darwin":
                subprocess.run(
                    ["osascript", "-e",
                     f'display notification "{msg}" with title "{title}"'],
                    check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif _SYSTEM == "Windows":
                try:
                    from plyer import notification
                    notification.notify(title=title, message=msg, timeout=3)
                except ImportError:
                    pass
            else:
                subprocess.run(["notify-send", title, msg],
                               check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
