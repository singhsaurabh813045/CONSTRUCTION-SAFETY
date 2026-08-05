# Construction Site Safety AI

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)
![YOLOv8](https://img.shields.io/badge/YOLOv8-FF3D00?logo=ultra-processed-people)
![OpenCV](https://img.shields.io/badge/OpenCV-5.5-25.11.0-0059FF?logo=opencv)
![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-DC143C?logo=pytorch)
![Streamlit](https://img.shields.io/badge/Streamlit-1.25-FF4B4B?logo=streamlit)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

Real-time **PPE compliance monitoring** and **hazard detection** system for construction sites using computer vision. Detects helmets, safety vests, masks, gloves, goggles, and boots in real-time CCTV footage.

---

## Overview

Construction sites are among the world's most dangerous work environments. Over 3.9 million injuries and 200,000+ fatalities occur annually in construction worldwide. The primary cause is **PPE non-compliance** — workers not wearing required safety equipment.

**Construction Site Safety AI** automates safety monitoring using computer vision:
- **Detect PPE** in real-time using YOLOv8 (11 classes including "no-" variants)
- **Track workers** across video frames with persistent IDs
- **Monitor safety zones** with automated violation detection
- **Generate alerts** for violations with visual, audio, and log notifications
- **Produce reports** for compliance auditing and safety analytics
- **Web dashboard** for live monitoring and configuration

---

## Table of Contents

- [Demo](#demo)
- [Features](#features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [PPE Classes](#ppe-classes)
- [Security Features](#security-features)
- [Testing](#testing)
- [Project Report](#project-report)
- [Contributing](#contributing)
- [License](#license)

---

## Demo

### Live Dashboard

![Dashboard](wwwroot/images/screenshots/dashboard.png)
*Streamlit dashboard with live video monitoring, compliance stats, and alert panel*

### Detection Output

![Detection](wwwroot/images/screenshots/detection.png)
*An annotated frame showing PPE detection with bounding boxes and compliance status*

---

## Features

| Feature | Description |
|---|---|
| **🔍 Real-time PPE Detection** | YOLOv8 detects 11 PPE classes in video streams |
| **👤 Worker Tracking** | SORT/DeepSORT tracks workers across frames with persistent IDs |
| **🏗️ Zone Monitoring** | Define safe, risk, and restricted zones with occupancy limits |
| **🚨 Instant Alerts** | Visual overlays, audio notifications, and log files for violations |
| **📊 Compliance Reporting** | Daily CSV reports and JSON incident logs with statistics |
| **📹 Web Dashboard** | Streamlit-based interactive interface for monitoring |
| **🎥 Multi-Source Input** | Webcam, video files, and RTSP/IP camera streams |
| **📱 Mock Mode** | Runs without GPU/model for testing and demos |
| **📈 Analytics** | Compliance rates, violation trends, and performance metrics |
| **🧪 Comprehensive Testing** | 31 test cases across 4 categories |

---

## Architecture

```mermaid
graph TD
    A[📹 Video Input<br/>Webcam / File / RTSP] --> B[YOLOv8 Detection<br/>PPE + Person Detection]
    B --> C[Worker Tracking<br/>SORT/DeepSORT]
    C --> D[Zone Analysis<br/>Occupancy & Violations]
    D --> E[PPE Compliance<br/>Check Required Gear]
    E --> F{Violation?}
    F -->|Yes| G[🚨 Alert System<br/>Visual + Audio + Log]
    F -->|No| H[✅ Compliant<br/>Update Stats]
    G --> I[Log Incident<br/>Screenshot + Report]
    H --> I
    I --> J[Annotated<br/>Output Frame]
    J --> A
    
    style A fill:#e1f5fe
    style B fill:#e8f5e9
    style C fill:#fff3e0
    style D fill:#f3e5f5
    style E fill:#e0f2f1
    style F fill:#ffcdd2
    style G fill:#ffebee
    style H fill:#e8f5e9
    style I fill:#fff8e1
    style J fill:#f1f8e9
```

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Language** | Python 3.10+ | Core development |
| **Deep Learning** | PyTorch 2.0+ | Neural network backend |
| **Object Detection** | YOLOv8 (Ultralytics) | Real-time PPE detection |
| **Computer Vision** | OpenCV 4.x | Video processing & annotation |
| **Tracking** | SORT/DeepSORT | Worker tracking |
| **Web Dashboard** | Streamlit 1.25+ | Interactive UI |
| **Data Analysis** | Pandas, NumPy | Data manipulation |
| **Database** | SQLite 3 | Incident logging |
| **Visualization** | Matplotlib | Charts & analytics |
| **Testing** | pytest | Automated testing |

---

## Project Structure

```
ConstructionSafetyAI/
├── src/
│   ├── detection/
│   │   └── safety_detector.py    # YOLOv8 detection & PPE validation
│   ├── tracking/
│   │   └── tracker.py            # Worker tracking (SORT)
│   ├── zones/
│   │   └── zone_manager.py       # Safety zone monitoring
│   ├── alerting/
│   │   └── alert_manager.py      # Alert generation & management
│   ├── reporting/
│   │   └── report_generator.py   # CSV/JSON report generation
│   ├── dashboard/
│   │   └── app.py                # Streamlit web dashboard
│   ├── utils/
│   │   ├── video_utils.py        # Video processing utilities
│   │   └── video_processor.py    # Main pipeline orchestrator
│   ├── config.py                 # Configuration settings
│   └── main.py                   # CLI entry point
├── tests/                        # 31 test cases (100% pass rate)
├── data/                         # Models & sample data
├── output/                       # Reports & logs
├── docs/                         # Documentation
└── create_presentation.py        # PPT generator
```

---

## Prerequisites

- Python 3.10+
- PyTorch 2.0+ (with CUDA for GPU support)
- OpenCV 4.x
- YOLOv8 model weights (download separately)

### Hardware Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| CPU | Intel i5 or AMD Ryzen 5 | Intel i7 or AMD Ryzen 7 |
| RAM | 8 GB | 16 GB |
| GPU | None (CPU mode) | NVIDIA GTX 1060+ (6GB VRAM) |
| Storage | 2 GB free | 5 GB free |

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/singhsaurabh813045/LIBRARY-MANAGEMENT.git
cd ConstructionSafetyAI
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download YOLOv8 Model

```bash
# Option A: Download pre-trained model
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# Option B: Use Ultralytics API to download
yolo task=detect mode=track model=yolov8n.pt
```

### 5. Create Directories

```bash
mkdir -p data/models output/logs output/reports
```

---

## Usage

### Command-Line Interface

```bash
# Run with webcam
python src/main.py --source 0 --conf 0.5

# Run with video file
python src/main.py --source data/sample_videos/construction_site.mp4 --output output/result.mp4

# Run with RTSP stream
python src/main.py --source rtsp://admin:password@192.168.1.100:554/stream --conf 0.6

# Save alerts to JSON
python src/main.py --source 0 --save-json

# Disable zone monitoring
python src/main.py --source 0 --no-zones

# Use custom model
python src/main.py --source 0 --model data/models/best.pt --conf 0.4

# Process limited frames (for testing)
python src/main.py --source data/sample.mp4 --max-frames 100
```

### Command-Line Arguments

| Argument | Type | Default | Description |
|---|---|---|---|
| `--source` | str | `"0"` | Video source (file, camera index, RTSP URL) |
| `--conf` | float | `0.5` | Confidence threshold |
| `--output` | str | `None` | Output video path |
| `--save-frames` | flag | `False` | Save frames when alerts trigger |
| `--no-zones` | flag | `False` | Disable zone monitoring |
| `--model` | str | `None` | Custom model path |
| `--save-json` | flag | `False` | Save alerts to JSON |
| `--max-frames` | int | `None` | Max frames to process |
| `--web` | flag | `False` | Launch Streamlit dashboard |

### Web Dashboard

```bash
streamlit run src/dashboard/app.py --server.port 8501
```

---

## PPE Classes

The system detects 11 PPE-related classes:

| Class ID | Class Name | Description |
|---|---|---|
| 0 | `helmet` | Hard hat/hardhat (properly worn) |
| 1 | `safety_vest` | High-visibility safety vest |
| 2 | `mask` | Face mask/respirator |
| 3 | `gloves` | Safety gloves |
| 4 | `goggles` | Safety goggles/shield |
| 5 | `boots` | Safety boots/footwear |
| 6 | `person` | Worker detection |
| 7 | `no_helmet` | Missing hard hat (violation) |
| 8 | `no_safety_vest` | Missing safety vest (violation) |
| 9 | `no_mask` | Missing face mask (violation) |
| 10 | `no_gloves` | Missing gloves (violation) |

### Default Required PPE

By default, the system checks for:
1. **Helmet** (Hard hat)
2. **Safety Vest** (High-visibility vest)

These can be configured in `src/config.py`.

---

## Detection Pipeline

```mermaid
sequenceDiagram
    participant V as Video Stream
    participant Y as YOLOv8 Detector
    participant T as Tracker (SORT)
    participant Z as Zone Manager
    participant A as Alert Manager
    participant R as Report Generator

    loop Per Frame
        V->>Y: Frame
        Y->>Y: Run inference
        Y->>T: Detections
        T->>T: Update tracks
        T->>Z: Tracked positions
        Z->>Z: Check zone violations
        Y->>A: PPE compliance check
        A->>A: Check for violations
        A->>A: Alert cooldown
        alt Violation Found
            A->>R: Log incident
            A->>V: Visual overlay
        end
        A->>V: Annotated frame
    end
```

---

## Security Features

### Input Validation
- Validates video source before opening
- Checks file existence and format
- Handles corrupted/malformed frames gracefully

### Error Handling
- Comprehensive try-catch blocks in all critical paths
- Fallback to mock mode when model is unavailable
- Graceful degradation for missing components

### Configuration Security
- Environment variable support for sensitive settings
- Configurable alert cooldown to prevent spam
- Thread-safe alert logging

---

## Testing

The project includes **31 test cases** across 4 categories with a **100% pass rate**.

### Test Categories

| Category | Tests | Coverage |
|---|---|---|
| Unit Tests | 15 | Detection, Tracking, Zones, Alerts, Utils |
| System Tests | 12 | End-to-end workflows |
| Validation Tests | 6 | PPE compliance, edge cases |
| Security Tests | 4 | Error handling, boundaries |

### Run Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
cd ConstructionSafetyAI
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ -v --cov=src --cov-report=html

# Run specific test module
python -m pytest tests/test_detector.py -v
```

### Test Results

```
tests/test_detector.py     .......  [100%]
tests/test_tracker.py      .........  [100%]
tests/test_zones.py        .......  [100%]
tests/test_alerts.py       .......  [100%]
tests/test_video_utils.py  ......  [100%]

============================== 31 passed in 2.45s ==============================
```

---

## Project Report

A comprehensive project report is available at [`PROJECT_REPORT.md`](PROJECT_REPORT.md), following the MP Online report format with:

- Certificate and Declarations
- Abstract
- Literature Review (existing PPE detection systems, datasets)
- System Analysis (functional/non-functional requirements, use cases, ERD)
- System Design (architecture, pipeline, class diagrams, database schema)
- Implementation Details (code snippets, module descriptions)
- Testing (31 test cases, validation, security testing)
- Results & Performance Metrics
- Conclusion & Future Scope
- References and Appendices

---

## PowerPoint Presentation

A 14-slide aesthetic presentation is available at `ConstructionSafetyAI_Presentation.pptx`:

1. Title Slide
2. The Problem
3. Our Solution
4. Technical Architecture
5. Technology Stack
6. PPE Detection Model
7. Detection Pipeline
8. Project Structure
9. Security & Compliance
10. Key Features
11. Demo Screenshots
12. Testing Strategy
13. Results & Performance
14. Conclusion & Future Work

---

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some feature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Use type hints for all functions
- Add docstrings for all classes and methods
- Write tests for new features
- Update documentation as needed

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgements

- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) for YOLOv8
- [OpenCV](https://opencv.org/) for computer vision tools
- [Construction-PPE Dataset](https://docs.ultralytics.com/datasets/detect/construction-ppe/) by Ultralytics
- [Construction Site Safety Dataset](https://www.kaggle.com/datasets/snehilsanyal/construction-site-safety-image-dataset-roboflow) by Snehil Sanyal
- [Streamlit](https://streamlit.io/) for the web dashboard

---

**Built with ❤️ using Python, YOLOv8, and OpenCV for construction site safety**

*GitHub: [singhsaurabh813045/LIBRARY-MANAGEMENT](https://github.com/singhsaurabh813045/LIBRARY-MANAGEMENT)*