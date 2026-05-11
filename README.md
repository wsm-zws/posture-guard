# Posture Guard

Real-time posture detection system using MediaPipe Pose and OpenCV. Monitors sitting posture via webcam and provides audio/visual alerts when poor posture is detected.

[Read this in Chinese](./README.zh-CN.md)

## Features

- Real-time pose estimation via webcam using MediaPipe Pose
- Head tilt, shoulder imbalance, and forward head posture analysis
- Configurable alert thresholds
- Audio alerts and on-screen visual feedback
- Background running with system tray support

## Requirements

- Python 3.8+
- Webcam

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

Press `q` to quit the preview window.

## Configuration

Edit `config.py` to adjust detection sensitivity, alert intervals, and display options.

## Project Structure

| File | Description |
|------|-------------|
| `main.py` | Entry point, camera loop, and UI |
| `pose_detector.py` | MediaPipe Pose wrapper |
| `posture_analyzer.py` | Posture scoring & rule engine |
| `alert_manager.py` | Audio/visual alert handling |
| `camera.py` | Camera abstraction layer |
| `config.py` | User-configurable parameters |

## License

MIT
