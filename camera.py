"""Camera capture wrapper."""
import cv2


class CameraError(Exception):
    pass


class Camera:
    def __init__(self, camera_id=0):
        self.camera_id = camera_id
        self._cap = None

    def open(self):
        self._cap = cv2.VideoCapture(self.camera_id)
        if not self._cap.isOpened():
            raise CameraError(f"Cannot open camera #{self.camera_id}")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._cap.set(cv2.CAP_PROP_FPS, 30)

    def read(self):
        if self._cap is None:
            return None
        ret, frame = self._cap.read()
        return frame if ret else None

    def release(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    @property
    def is_open(self):
        return self._cap is not None and self._cap.isOpened()
