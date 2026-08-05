"""
Construction Site Safety AI - Alert System Module
Manages alert generation, notification, and logging for safety violations.
"""
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import threading
import time

from config import config

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Severity levels for safety alerts."""
    INFO = "info"
    WARNING = "warning"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(Enum):
    """Types of safety alerts."""
    PPE_VIOLATION = "ppe_violation"
    ZONE_VIOLATION = "zone_violation"
    PROXIMITY_WARNING = "proximity_warning"
    OVERCROWDING = "overcrowding"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SYSTEM_ERROR = "system_error"


@dataclass
class Alert:
    """Represents a safety alert."""
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    message: str
    description: str
    timestamp: str
    bbox: Optional[tuple] = None
    worker_id: Optional[int] = None
    frame_number: Optional[int] = None
    image_path: Optional[str] = None
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert alert to dictionary for JSON serialization."""
        data = asdict(self)
        data["alert_type"] = self.alert_type.value
        data["severity"] = self.severity.value
        return data


class AlertManager:
    """
    Manages alert generation, notification, and logging.
    """
    
    def __init__(self):
        self.alerts: List[Alert] = []
        self.alert_history: List[Alert] = []
        self._lock = threading.Lock()
        self._last_alert_time: Dict[str, float] = {}
        self.cooldown_seconds = config.alerts.alert_cooldown_seconds
        self._alert_counter = 0
        
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup alert log file."""
        log_path = config.get_log_path("alerts.log")
        logging.basicConfig(
            filename=str(log_path),
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
    
    def _generate_alert_id(self) -> str:
        """Generate a unique alert ID."""
        self._alert_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"ALT-{timestamp}-{self._alert_counter:04d}"
    
    def _should_alert(self, alert_type: str) -> bool:
        """Check if enough time has passed since the last alert of this type."""
        now = time.time()
        last_time = self._last_alert_time.get(alert_type, 0)
        
        if now - last_time >= self.cooldown_seconds:
            self._last_alert_time[alert_type] = now
            return True
        return False
    
    def check_and_create_alerts(
        self,
        person_detections: List,
        hazards: List[Dict],
        frame_number: int = 0,
        save_screenshot: bool = False,
        frame=None
    ) -> List[Alert]:
        """
        Check for violations and create alerts.
        
        Args:
            person_detections: List of PersonDetection objects
            hazards: List of detected hazards
            frame_number: Current frame number
            save_screenshot: Whether to save a screenshot
            frame: Current frame for screenshot
            
        Returns:
            List of new alerts
        """
        new_alerts = []
        
        with self._lock:
            # Check PPE violations
            for person in person_detections:
                if not person.is_compliant:
                    alert_key = f"ppe_violation_{person.detection.class_name}"
                    if not self._should_alert(alert_key):
                        continue
                    
                    missing = ", ".join(person.missing_ppe)
                    alert = Alert(
                        alert_id=self._generate_alert_id(),
                        alert_type=AlertType.PPE_VIOLATION,
                        severity=AlertSeverity.HIGH if len(person.missing_ppe) >= 2 else AlertSeverity.MEDIUM,
                        message=f"PPE Violation: Missing {missing}",
                        description=f"Worker (ID: {person.tracked_id}) is missing required PPE: {missing}",
                        timestamp=datetime.now().isoformat(),
                        bbox=person.detection.bbox,
                        worker_id=person.tracked_id,
                        frame_number=frame_number
                    )
                    
                    if save_screenshot and frame is not None:
                        alert.image_path = self._save_screenshot(frame, alert.alert_id)
                    
                    self.alerts.append(alert)
                    self.alert_history.append(alert)
                    new_alerts.append(alert)
                    self._log_alert(alert)
            
            # Check hazards
            for hazard in hazards:
                alert_key = hazard.get("type", "unknown")
                if not self._should_alert(alert_key):
                    continue
                
                severity_map = {
                    "HIGH": AlertSeverity.HIGH,
                    "MEDIUM": AlertSeverity.MEDIUM,
                    "LOW": AlertSeverity.INFO
                }
                
                alert = Alert(
                    alert_id=self._generate_alert_id(),
                    alert_type=AlertType(hazard.get("type", "hazard").lower()),
                    severity=severity_map.get(hazard.get("severity", "MEDIUM"), AlertSeverity.MEDIUM),
                    message=f"{hazard.get('type', 'HAZARD')}: {hazard.get('description', '')}",
                    description=hazard.get("description", "Unknown hazard detected"),
                    timestamp=datetime.now().isoformat(),
                    bbox=hazard.get("bbox"),
                    frame_number=frame_number
                )
                
                if save_screenshot and frame is not None:
                    alert.image_path = self._save_screenshot(frame, alert.alert_id)
                
                self.alerts.append(alert)
                self.alert_history.append(alert)
                new_alerts.append(alert)
                self._log_alert(alert)
        
        return new_alerts
    
    def _save_screenshot(self, frame, alert_id: str) -> str:
        """Save a screenshot for an alert."""
        import cv2
        
        screenshot_dir = Path(config.screenshots_dir)
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{alert_id}_{timestamp}.png"
        filepath = screenshot_dir / filename
        
        cv2.imwrite(str(filepath), frame)
        logger.info(f"Screenshot saved: {filepath}")
        return str(filepath)
    
    def _log_alert(self, alert: Alert):
        """Log an alert."""
        level = logging.WARNING if alert.severity in [AlertSeverity.HIGH, AlertSeverity.CRITICAL] else logging.INFO
        logger.log(level, f"Alert: {alert.alert_type.value} | {alert.message}")
        
        # Also log to TempData-style output
        severity_label = alert.severity.value.upper()
        print(f"[{severity_label}] {alert.message}")
    
    def get_unacknowledged_alerts(self) -> List[Alert]:
        """Get all unacknowledged alerts."""
        return [a for a in self.alerts if not a.acknowledged]
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str = "admin"):
        """Acknowledge an alert."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                alert.acknowledged_by = acknowledged_by
                alert.acknowledged_at = datetime.now().isoformat()
                logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
                break
    
    def save_alerts_to_json(self, filepath: str = None):
        """Save all alerts to a JSON file."""
        filepath = filepath or str(config.get_output_path("alerts.json"))
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "total_alerts": len(self.alert_history),
            "unacknowledged": len(self.get_unacknowledged_alerts()),
            "alerts": [a.to_dict() for a in self.alert_history]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Alerts saved to: {filepath}")
    
    def generate_alert_summary(self) -> Dict:
        """Generate a summary of alerts."""
        summary = {
            "total": len(self.alert_history),
            "by_severity": {},
            "by_type": {},
            "unacknowledged": len(self.get_unacknowledged_alerts()),
            "acknowledged": len(self.alerts) - len(self.get_unacknowledged_alerts())
        }
        
        for alert in self.alert_history:
            sev = alert.severity.value
            typ = alert.alert_type.value
            summary["by_severity"][sev] = summary["by_severity"].get(sev, 0) + 1
            summary["by_type"][typ] = summary["by_type"].get(typ, 0) + 1
        
        return summary


class AlertRenderer:
    """Renders alert information on video frames."""
    
    COLORS = {
        AlertSeverity.INFO: (255, 255, 0),       # Cyan
        AlertSeverity.WARNING: (0, 255, 255),    # Yellow
        AlertSeverity.MEDIUM: (0, 165, 255),     # Orange
        AlertSeverity.HIGH: (0, 0, 255),         # Red
        AlertSeverity.CRITICAL: (0, 0, 255),     # Red
    }
    
    @staticmethod
    def render_alerts(frame, alerts: List[Alert], max_display: int = 5):
        """
        Render active alerts on a frame.
        
        Args:
            frame: Input frame
            alerts: List of alerts to display
            max_display: Maximum number of alerts to show
            
        Returns:
            Annotated frame
        """
        import cv2
        
        annotated = frame.copy()
        height = annotated.shape[0]
        
        # Show alert count in top-right corner
        alert_count = len(alerts)
        if alert_count > 0:
            color = AlertRenderer.COLORS.get(alerts[0].severity, (0, 0, 255))
            cv2.rectangle(annotated, (width - 200, 10), (width, 60), color, -1)
            cv2.putText(
                annotated,
                f"ALERTS: {alert_count}",
                (width - 180, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )
        
        # Show recent alerts at bottom
        y_offset = height - 10
        for i, alert in enumerate(alerts[-max_display:]):
            if i >= max_display:
                break
            color = AlertRenderer.COLORS.get(alert.severity, (0, 0, 255))
            text = f"[{alert.severity.value.upper()}] {alert.message}"
            
            # Draw background
            cv2.rectangle(
                annotated,
                (10, y_offset - 20),
                (annotated.shape[1] - 10, y_offset),
                (0, 0, 0),
                -1
            )
            cv2.putText(
                annotated,
                text,
                (15, y_offset - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1
            )
            y_offset -= 25
        
        return annotated
