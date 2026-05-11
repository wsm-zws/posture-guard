"""MediaPipe pose landmarker (tasks API, MediaPipe 0.10+)."""
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class PoseDetector:
    def __init__(self, model_path, detection_confidence=0.5,
                 tracking_confidence=0.5):
        options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.IMAGE,
            min_pose_detection_confidence=detection_confidence,
            min_pose_presence_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self.landmarker = vision.PoseLandmarker.create_from_options(options)
        self.mp_image = mp.Image

    def detect(self, frame_bgr):
        """Returns PoseLandmarkerResult."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = self.mp_image(image_format=mp.ImageFormat.SRGB, data=rgb)
        return self.landmarker.detect(image)

    def get_landmarks(self, result):
        """Returns list of NormalizedLandmark for first detected person, or None."""
        if result.pose_landmarks and len(result.pose_landmarks) > 0:
            return result.pose_landmarks[0]
        return None

    def draw_landmarks(self, frame_bgr, result):
        """Draw pose skeleton on BGR frame."""
        if not result.pose_landmarks or len(result.pose_landmarks) == 0:
            return
        h, w = frame_bgr.shape[:2]
        landmarks = result.pose_landmarks[0]

        # Connections as pairs of landmark indices (COCO topology)
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 7),
            (0, 4), (4, 5), (5, 6), (6, 8),
            (9, 10), (11, 12), (11, 13), (13, 15),
            (12, 14), (14, 16), (15, 17), (15, 19),
            (15, 21), (16, 18), (16, 20), (16, 22),
            (17, 19), (18, 20), (23, 24), (23, 25),
            (24, 26), (25, 27), (26, 28), (27, 29),
            (27, 31), (28, 30), (28, 32), (29, 31), (30, 32),
            (11, 23), (12, 24),
        ]

        # Draw connections
        for start, end in connections:
            if start >= len(landmarks) or end >= len(landmarks):
                continue
            x1 = int(landmarks[start].x * w)
            y1 = int(landmarks[start].y * h)
            x2 = int(landmarks[end].x * w)
            y2 = int(landmarks[end].y * h)
            cv2.line(frame_bgr, (x1, y1), (x2, y2), (0, 255, 0), 2)

        # Draw landmark dots
        for lm in landmarks:
            x = int(lm.x * w)
            y = int(lm.y * h)
            cv2.circle(frame_bgr, (x, y), 3, (0, 255, 255), -1)

    def close(self):
        self.landmarker.close()
