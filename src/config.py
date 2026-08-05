"""
Construction Site Safety AI - Configuration Module
Central configuration for all system parameters.
"""
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Tuple, Optional


BASE_DIR = Path(__file__).resolve().parent.parent.parent

DATA_DIR = BASE_DIR / "data"
MODELS_DIR = DATA_DIR / "models"
SAMPLE_VIDEOS_DIR = DATA_DIR / "sample_videos"
SAMPLE_IMAGES_DIR = DATA_DIR / "sample_images"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = OUTPUT_DIR / "logs"
REPORTS_DIR = OUTPUT_DIR / "reports"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

for directory in [MODELS_DIR, SAMPLE_VIDEOS_DIR, SAMPLE_IMAGES_DIR, OUTPUT_DIR, LOGS_DIR, REPORTS_DIR, SCREENSHOTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


@dataclass
class ModelConfig:
    """Configuration for the PPE detection model."""
    model_path: str = "yolov8n.pt"
    conf_threshold: float = 0.5
    iou_threshold: float = 0.45
    device: str = "cuda"
    input_size: int = 640
    max_det: int = 300
    classes: List[int] = field(default_factory=lambda: [0, 1, 2, 3, 4, 5, 6, 7, 8])


@dataclass
class VideoConfig:
    """Configuration for video processing."""
    frame_width: int = 1280
    frame_height: int = 720
    fps: float = 30.0
    max_frame_size: int = 25200000


@dataclass
class PPEConfig:
    """Configuration for PPE compliance rules."""
    required_ppe: List[str] = field(default_factory=lambda: ["helmet", "safety_vest"])
    ppe_classes: dict = field(default_factory=lambda: {
        "helmet": 0,
        "safety_vest": 1,
        "mask": 2,
        "gloves": 3,
        "goggles": 4,
        "boots": 5,
        "person": 6,
        "no_helmet": 7,
        "no_safety_vest": 8,
    })
    person_class_id: int = 6
    ppe_to_person_iou_threshold: float = 0.1
    missing_ppe_alert_threshold: float = 0.3


@dataclass
class ZoneConfig:
    """Configuration for safety zones."""
    zone_definitions: List[dict] = field(default_factory=list)
    max_zone_occupancy: int = 5
    min_safe_distance: float = 1.0  # meters


@dataclass
class AlertConfig:
    """Configuration for alert system."""
    audio_enabled: bool = True
    visual_overlay: bool = True
    alert_cooldown_seconds: int = 5
    log_to_file: bool = True
    log_to_database: bool = True
    smtp_enabled: bool = False
    webhook_url: Optional[str] = None


class Config:
    """Main configuration class combining all sub-configs."""

    def __init__(self):
        self.model = ModelConfig()
        self.video = VideoConfig()
        self.ppe = PPEConfig()
        self.zones = ZoneConfig()
        self.alerts = AlertConfig()
        self.base_dir = BASE_DIR

    def get_model_path(self, model_name: str = None) -> str:
        """Get the full path for a model file."""
        name = model_name or self.model.model_path
        return str(MODELS_DIR / name)

    def get_sample_video(self, video_name: str = "construction_site.mp4") -> str:
        """Get the full path for a sample video."""
        return str(SAMPLE_VIDEOS_DIR / video_name)

    def get_output_path(self, filename: str) -> str:
        """Get the full path for an output file."""
        return str(OUTPUT_DIR / filename)

    def get_log_path(self, filename: str = "incidents.log") -> str:
        """Get the full path for a log file."""
        return str(LOGS_DIR / filename)

    def get_report_path(self, filename: str = "daily_report.csv") -> str:
        """Get the full path for a report file."""
        return str(REPORTS_DIR / filename)


config = Config()
