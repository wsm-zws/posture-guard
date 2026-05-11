"""Posture analysis: forward head, hunchback, side tilt detection."""
import math
from mediapipe.tasks.python.vision import PoseLandmark


class PostureResult:
    def __init__(self):
        self.is_good = True
        self.forward_head_deg = 0.0
        self.forward_head_ratio = 0.0
        self.spine_angle_deg = 0.0
        self.shoulder_tilt_deg = 0.0
        self.has_forward_head = False
        self.has_hunchback = False
        self.has_side_tilt = False
        self.messages = []


class PostureAnalyzer:
    def __init__(self, forward_head_threshold=18.0, hunchback_threshold=15.0):
        self.fwd_head_threshold = forward_head_threshold
        self.hunch_threshold = hunchback_threshold
        self.L = PoseLandmark

    def analyze(self, landmarks):
        """Analyze one frame of landmarks. Returns PostureResult."""
        result = PostureResult()
        if landmarks is None:
            result.messages.append("No person detected")
            return result

        le = landmarks[self.L.LEFT_EAR.value]
        re = landmarks[self.L.RIGHT_EAR.value]
        ls = landmarks[self.L.LEFT_SHOULDER.value]
        rs = landmarks[self.L.RIGHT_SHOULDER.value]
        lh = landmarks[self.L.LEFT_HIP.value]
        rh = landmarks[self.L.RIGHT_HIP.value]
        nose = landmarks[self.L.NOSE.value]

        # Midpoints
        ear_x = (le.x + re.x) / 2
        ear_y = (le.y + re.y) / 2
        sh_x = (ls.x + rs.x) / 2
        sh_y = (ls.y + rs.y) / 2
        hip_x = (lh.x + rh.x) / 2

        sh_width = abs(rs.x - ls.x)
        if sh_width < 0.015:
            result.messages.append("Person too far")
            return result

        body_height = abs(sh_y - (lh.y + rh.y) / 2)
        if body_height < 0.05:
            result.messages.append("Partial body visible")
            return result

        # ── Forward head ──
        dx = ear_x - sh_x
        dy = ear_y - sh_y
        fwd_deg = abs(math.degrees(math.atan2(dx, -dy)))
        fwd_ratio = dx / sh_width
        result.forward_head_deg = fwd_deg
        result.forward_head_ratio = fwd_ratio

        if fwd_deg > self.fwd_head_threshold and fwd_ratio > 0.15:
            result.has_forward_head = True

        # ── Hunchback ──
        spine_dx = sh_x - hip_x
        spine_dy = sh_y - (lh.y + rh.y) / 2
        spine_deg = abs(math.degrees(math.atan2(spine_dx, -spine_dy)))
        result.spine_angle_deg = spine_deg

        # z values: meters, ~centered at hip.  negative = closer to camera.
        shoulder_z = (ls.z + rs.z) / 2
        hip_z = (lh.z + rh.z) / 2
        rounded = shoulder_z < hip_z - 0.06  # shoulders 6cm+ forward of hips
        nose_ahead = abs(nose.x - sh_x) / sh_width > 0.35

        if spine_deg > self.hunch_threshold and (rounded or nose_ahead):
            result.has_hunchback = True

        # ── Side tilt ──
        tilt = abs(math.degrees(math.atan2(rs.y - ls.y, rs.x - ls.x)))
        result.shoulder_tilt_deg = tilt

        # ── Assemble messages ──
        parts = []
        if result.has_forward_head:
            parts.append(f"Forward head {fwd_deg:.0f}°")
        if result.has_hunchback:
            parts.append(f"Hunched {spine_deg:.0f}°")
        if tilt > 25:
            result.has_side_tilt = True
            parts.append(f"Tilt {tilt:.0f}°")

        result.is_good = not (result.has_forward_head or result.has_hunchback)
        result.messages = parts if parts else ["Good posture  "]
        return result
