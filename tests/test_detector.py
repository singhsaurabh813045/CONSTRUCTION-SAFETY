"""Tests for the SafetyDetector class."""
import pytest
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from detection.safety_detector import SafetyDetector, Detection, PersonDetection, FrameAnnotator


class TestDetection:
    """Tests for the Detection dataclass."""
    
    def test_detection_creation(self):
        det = Detection(
            class_id=0,
            class_name="helmet",
            confidence=0.95,
            bbox=(10, 20, 100, 150),
            center=(55, 85)
        )
        assert det.class_id == 0
        assert det.class_name == "helmet"
        assert det.confidence == 0.95
        assert det.area == (100 - 10) * (150 - 20)


class TestPersonDetection:
    """Tests for the PersonDetection dataclass."""
    
    def test_person_detection_defaults(self):
        det = Detection(
            class_id=6,
            class_name="person",
            confidence=0.9,
            bbox=(0, 0, 100, 200),
            center=(50, 100)
        )
        person = PersonDetection(detection=det)
        assert person.is_compliant is False
        assert person.missing_ppe == []
        assert person.ppe_items == {}


class TestSafetyDetector:
    """Tests for the SafetyDetector class."""
    
    def test_detector_initialization(self):
        detector = SafetyDetector(conf_threshold=0.5)
        assert detector.conf_threshold == 0.5
    
    def test_mock_detection(self):
        """Test detection with mock model (no actual model loaded)."""
        detector = SafetyDetector(model_path=None, conf_threshold=0.5)
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        detections = detector.detect(frame)
        assert len(detections) > 0  # Mock detections should be generated
        assert any(d.class_name == "person" for d in detections)
    
    def test_ppe_compliance_check(self):
        detector = SafetyDetector(model_path=None, conf_threshold=0.5)
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        detections = detector.detect(frame)
        persons = detector.check_ppe_compliance(detections)
        assert isinstance(persons, list)
        for person in persons:
            assert isinstance(person.is_compliant, bool)
            assert isinstance(person.missing_ppe, list)
            assert isinstance(person.compliance_score, float)


class TestFrameAnnotator:
    """Tests for the FrameAnnotator class."""
    
    def test_annotate_frame(self):
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        det = Detection(
            class_id=6,
            class_name="person",
            confidence=0.9,
            bbox=(100, 100, 200, 300),
            center=(150, 200)
        )
        person = PersonDetection(detection=det, missing_ppe=["helmet"])
        annotated = FrameAnnotator.annotate_frame(frame, [person], [])
        assert annotated is not None
        assert annotated.shape == frame.shape
