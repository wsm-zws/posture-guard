# Posture Guard（姿势守护者）

基于 MediaPipe Pose 和 OpenCV 的实时姿态检测系统。通过摄像头监测坐姿，在检测到不良姿势时发出音视频警报。

## 功能特点

- 通过摄像头实时姿态估计（MediaPipe Pose）
- 头部倾斜、肩膀不平衡、头部前倾姿势分析
- 可配置的警报阈值
- 音频警报和屏幕视觉反馈
- 后台运行，支持系统托盘

## 系统要求

- Python 3.8+
- 摄像头

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
python -m src
```

按下 `q` 键退出预览窗口。

## 配置

编辑 `config.py` 文件可调整检测灵敏度、警报间隔和显示选项。

## 项目结构

```
posture-guard/
├── src/                    # Python 包
│   ├── main.py             # 入口
│   ├── gui.py              # Tkinter 界面
│   ├── worker.py           # 摄像头处理线程
│   ├── config.py           # 配置管理
│   ├── camera.py           # 摄像头抽象层
│   ├── pose_detector.py    # MediaPipe Pose 封装
│   ├── posture_analyzer.py # 姿态评分和规则引擎
│   └── alert_manager.py    # 音视频警报处理
├── tests/                  # 测试
├── resources/              # 模型、图标等
├── requirements.txt
└── README.zh-CN.md
```

## 许可证

MIT
