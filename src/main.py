"""Posture Guard — entry point.

Usage:
    python -m src
    python src/main.py
"""
import logging

from .config import MODEL_PATH
from .gui import PostureGuardApp

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("posture-guard")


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
