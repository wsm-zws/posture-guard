"""Configuration management for Posture Guard."""
import json
from pathlib import Path

CONFIG_DIR = Path.home() / ".posture-guard"
CONFIG_FILE = CONFIG_DIR / "config.json"
MODEL_PATH = CONFIG_DIR / "pose_landmarker_lite.task"

DEFAULT_CONFIG = {
    "forward_head_threshold": 18.0,
    "hunchback_threshold": 15.0,
    "bad_posture_frames": 15,
    "alert_cooldown": 8.0,
    "camera_id": 0,
    "detection_confidence": 0.5,
    "tracking_confidence": 0.5,
    "sound_enabled": True,
    "notification_enabled": True,
}


def load():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return {**DEFAULT_CONFIG, **json.load(f)}
    return dict(DEFAULT_CONFIG)


def save(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
