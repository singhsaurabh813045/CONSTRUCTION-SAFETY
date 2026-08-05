"""
Construction Site Safety AI - Detection Module
Handles PPE detection, person-to-PPE matching, and compliance checking.
"""
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

from config import config

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    """Represents a single object detection."""
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # (x, y, x2, y2)
    center: Tuple[float, float]
    
    @property
    def area(self) -> int:
        x, y, x2, y2 = self.bbox
        return (x2 - x) * (y2 - y)


@dataclass
class PersonDetection:
    """Represents a detected person with associated PPE."""
    detection: Detection
    tracked_id: Optional[int] = None
    ppe_items: Dict[str, Optional[Detection]] = None
    is_compliant: bool = False
    missing_ppe: List[str] = None
    compliance_score: float = 0.0
    
    def __post_init__(self):
        if self.ppe_items is None:
            self.ppe_items = {}
        if self.missing_ppe is None:
            self.missing_ppe = []


class SafetyDetector:
    """
    Main detection class for construction site safety monitoring.
    Uses YOLOv8 for PPE detection and compliance checking.
    """

    def __init__(self, model_path: str = None, conf_threshold: float = 0.5):
        self.model_path = model_path or config.get_model_path()
        self.conf_threshold = conf_threshold
        self.iou_threshold = config.model.iou_threshold
        self.model = self._load_model() if model_path is not None else None
        self.class_names = self._get_class_names()
        logger.info(f"SafetyDetector initialized with model: {self.model_path}")

    def _load_model(self):
        """Load the YOLOv8 model."""
        try:
            from ultralytics import YOLO
            model = YOLO(self.model_path)
            logger.info(f"Model loaded successfully: {self.model_path}")
            return model
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            logger.warning("Creating mock detector for demonstration purposes")
            return None

    def _get_class_names(self) -> Dict[int, str]:
        """Get class names from the model or use default mapping."""
        default_classes = config.ppe.ppe_classes
        if self.model and hasattr(self.model, 'names'):
            return self.model.names
        return {v: k for k, v in default_classes.items()}

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run PPE detection on a frame.
        
        Args:
            frame: Input image frame (BGR format from OpenCV)
            
        Returns:
            List of Detection objects
        """
        if self.model is None:
            return self._mock_detect(frame)
        
        results = self.model(frame, conf=self.conf_threshold, iou=self.iou_threshold)
        detections = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                center = ((x1 + x2) / 2, (y2 - y1) / 2 + y1)
                class_name = self.class_names.get(cls_id, f"class_{cls_id}")
                
                detections.append(Detection(
                    class_id=cls_id,
                    class_name=class_name,
                    confidence=conf,
                    bbox=(x1, y1, x2, y2),
                    center=center
                ))
        
        return detections

    def _mock_detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Mock detection for demonstration when no model is loaded.
        Simulates detecting people and PPE in fixed positions.
        """
        height, width = frame.shape[:2]
        mock_detections = []
        
        # Simulate detecting 2-3 people with some PPE
        num_people = np.random.randint(2, 4)
        
        for i in range(num_people):
            x1 = int(width * 0.15 + i * width * 0.25 + np.random.randint(-20, 20))
            y1 = int(height * 0.3 + np.random.randint(-30, 30))
            x2 = x1 + int(width * 0.1)
            y2 = y1 + int(height * 0.4)
            
            # Person detection
            mock_detections.append(Detection(
                class_id=6,
                class_name="person",
                confidence=0.92,
                bbox=(x1, y1, x2, y2),
                center=((x1 + x2) / 2, (y1 + y2) / 2)
            ))
            
            # Simulate PPE - sometimes missing helmet
            if np.random.random() > 0.3:  # 70% chance of helmet
                mock_detections.append(Detection(
                    class_id=0,
                    class_name="helmet",
                    confidence=0.88,
                    bbox=(x1 + 5, y1 + 5, x1 + 35, y1 + 35),
                    center=((x1 + 5 + x1 + 35) / 2, (y1 + 5 + y1 + 35) / 2)
                ))
            else:
                # Missing helmet
                mock_detections.append(Detection(
                    class_id=7,
                    class_name="no_helmet",
                    confidence=0.85,
                    bbox=(x1 + 5, y1 + 5, x1 + 35, y1 + 35),
                    center=((x1 + 5 + x1 + 35) / 2, (y1 + 5 + y1 + 35) / 2)
                ))
            
            # Safety vest (always present in mock)
            mock_detections.append(Detection(
                class_id=1,
                class_name="safety_vest",
                confidence=0.91,
                bbox=(x1, y1 + 40, x2, y2),
                center=((x1 + x2) / 2, (y1 + 40 + y2) / 2)
            ))
        
        return mock_detections

    def check_ppe_compliance(self, detections: List[Detection]) -> List[PersonDetection]:
        """
        Check PPE compliance for detected persons.
        
        Args:
            detections: List of all detections from the frame
            
        Returns:
            List of PersonDetection objects with compliance status
        """
        persons = [d for d in detections if d.class_name == "person"]
        ppe_items = [d for d in detections if d.class_name != "person"]
        
        person_detections = []
        
        for person_det in persons:
            person = PersonDetection(
                detection=person_det,
                ppe_items={},
                missing_ppe=[]
            )
            
            # Match PPE items to person based on overlap/IoU
            for ppe in ppe_items:
                if self._is_ppe_associated_with_person(ppe, person_det):
                    person.ppe_items[ppe.class_name] = ppe
            
            # Check compliance
            required = config.ppe.required_ppe
            for req in required:
                if req not in person.ppe_items:
                    # Check for "no_" variant
                    no_req = f"no_{req}"
                    if no_req in person.ppe_items:
                        person.missing_ppe.append(req)
                    elif req not in person.ppe_items:
                        person.missing_ppe.append(req)
            
            person.is_compliant = len(person.missing_ppe) == 0
            person.compliance_score = 1.0 - (len(person.missing_ppe) / len(required))
            
            person_detections.append(person)
        
        return person_detections

    def _is_ppe_associated_with_person(self, ppe: Detection, person: Detection) -> bool:
        """Check if a PPE item is associated with a person based on IoU."""
        x1, y1, x2, y2 = ppe.bbox
        px1, py1, px2, py2 = person.bbox
        
        ix1 = max(x1, px1)
        iy1 = max(y1, py1)
        ix2 = min(x2, px2)
        iy2 = min(y2, py2)
        
        if ix1 >= ix2 or iy1 >= iy2:
            return False
        
        intersection = (ix2 - ix1) * (iy2 - iy1)
        ppe_area = ppe.area
        union = ppe_area + person.area - intersection
        
        if union == 0:
            return False
        
        iou = intersection / union
        ppe_area_in_person = intersection / ppe_area if ppe_area > 0 else 0
        
        return iou > 0.05 or ppe_area_in_person > config.ppe.ppe_to_person_iou_threshold

    def detect_hazards(self, frame: np.ndarray, detections: List[Detection]) -> List[Dict]:
        """
        Detect hazardous situations in the frame.
        
        Args:
            frame: Input frame
            detections: Current frame detections
            
        Returns:
            List of hazard dictionaries
        """
        hazards = []
        height, width = frame.shape[:2]
        
        # Check for unauthorized personnel (people without PPE in restricted zones)
        person_detections = self.check_ppe_compliance(detections)
        
        for person in person_detections:
            if not person.is_compliant:
                hazards.append({
                    "type": "PPE_VIOLATION",
                    "severity": "HIGH" if len(person.missing_ppe) >= 2 else "MEDIUM",
                    "description": f"Worker missing: {', '.join(person.missing_ppe)}",
                    "bbox": person.detection.bbox,
                    "timestamp": datetime.now().isoformat(),
                    "confidence": person.compliance_score
                })
        
        # Check for overcrowding (simplified)
        if len(person_detections) > config.zones.max_zone_occupancy:
            hazards.append({
                "type": "OVERCROWDING",
                "severity": "HIGH",
                "description": f"Too many workers ({len(person_detections)}) in area",
                "bbox": (0, 0, width, height),
                "timestamp": datetime.now().isoformat(),
                "confidence": 0.9
            })
        
        # Check for unauthorized area access (simplified - people near equipment)
        machinery = [d for d in detections if d.class_name in ["machinery", "vehicle"]]
        for mach in machinery:
            for person in person_detections:
                if self._is_ppe_associated_with_person(mach, person.detection):
                    hazards.append({
                        "type": "PROXIMITY_WARNING",
                        "severity": "MEDIUM",
                        "description": "Worker too close to heavy machinery",
                        "bbox": person.detection.bbox,
                        "timestamp": datetime.now().isoformat(),
                        "confidence": 0.8
                    })
        
        return hazards


class FrameAnnotator:
    """Annotates frames with detection results and safety information."""

    # Colors (BGR format for OpenCV)
    COLORS = {
        "helmet": (0, 255, 255),        # Yellow
        "safety_vest": (0, 165, 255),    # Orange
        "mask": (255, 255, 0),           # Cyan
        "gloves": (255, 0, 255),         # Magenta
        "goggles": (0, 255, 0),          # Green
        "boots": (255, 0, 128),          # Pinkish
        "person": (255, 255, 255),       # White
        "no_helmet": (0, 0, 255),        # Red
        "no_safety_vest": (0, 0, 255),   # Red
    }

    @staticmethod
    def annotate_frame(frame: np.ndarray, person_detections: List[PersonDetection],
                      hazards: List[Dict] = None) -> np.ndarray:
        """
        Annotate a frame with detection results.
        
        Args:
            frame: Input frame
            person_detections: List of PersonDetection objects
            hazards: List of detected hazards
            
        Returns:
            Annotated frame
        """
        annotated = frame.copy()
        
        for person in person_detections:
            det = person.detection
            x1, y1, x2, y2 = det.bbox
            
            # Determine color based on compliance
            if person.is_compliant:
                color = (0, 255, 0)  # Green for compliant
            else:
                color = (0, 0, 255)  # Red for non-compliant
            
            # Draw person bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            
            # Draw compliance status
            status = "COMPLIANT" if person.is_compliant else "NON-COMPLIANT"
            cv2.putText(
                annotated,
                f"ID:{person.tracked_id or '-'} {status} ({person.compliance_score:.0%})",
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )
            
            # Draw PPE items
            for ppe_name, ppe_det in person.ppe_items.items():
                px1, py1, px2, py2 = ppe_det.bbox
                ppe_color = FrameAnnotator.COLORS.get(ppe_name, (0, 255, 255))
                cv2.rectangle(annotated, (px1, py1), (px2, py2), ppe_color, 1)
                cv2.putText(
                    annotated,
                    f"{ppe_name}: {ppe_det.confidence:.2f}",
                    (px1, py1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.3,
                    ppe_color,
                    1
                )
            
            # Draw missing PPE
            for missing in person.missing_ppe:
                cv2.putText(
                    annotated,
                    f"MISSING: {missing.upper()}",
                    (x1, y2 + 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 0, 255),
                    2
                )
        
        # Draw hazards overlay
        if hazards:
            for hazard in hazards:
                if hazard["severity"] == "HIGH":
                    color = (0, 0, 255)
                elif hazard["severity"] == "MEDIUM":
                    color = (0, 165, 255)
                else:
                    color = (0, 255, 255)
                
                x1, y1, x2, y2 = hazard["bbox"]
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)
                cv2.putText(
                    annotated,
                    f"[{hazard['severity']}] {hazard['type']}",
                    (x1, y1 - 25),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    color,
                    2
                )
        
        # Add overlay info
        cv2.putText(
            annotated,
            f"Persons: {len(person_detections)} | "
            f"Compliant: {sum(1 for p in person_detections if p.is_compliant)} | "
            f"Violations: {sum(1 for p in person_detections if not p.is_compliant)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )
        
        return annotated
