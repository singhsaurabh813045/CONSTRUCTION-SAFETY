"""Tests for the tracker module."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tracking.tracker import SimpleTracker, TrackedPerson


class TestSimpleTracker:
    
    def test_tracker_initialization(self):
        tracker = SimpleTracker(max_lost=30, iou_threshold=0.3)
        assert tracker.max_lost == 30
        assert tracker.iou_threshold == 0.3
        assert len(tracker.tracks) == 0
    
    def test_empty_detections(self):
        tracker = SimpleTracker()
        track_ids = tracker.update([])
        assert track_ids == []
    
    def test_first_detection(self):
        tracker = SimpleTracker()
        bboxes = [(100, 100, 200, 200)]
        track_ids = tracker.update(bboxes)
        assert len(track_ids) == 1
        assert track_ids[0] == 0
    
    def test_multiple_detections(self):
        tracker = SimpleTracker()
        bboxes = [(100, 100, 200, 200), (300, 300, 400, 400), (500, 500, 600, 600)]
        track_ids = tracker.update(bboxes)
        assert len(track_ids) == 3
        assert set(track_ids) == {0, 1, 2}
    
    def test_track_persistence(self):
        tracker = SimpleTracker()
        bboxes = [(100, 100, 200, 200)]
        track_ids_1 = tracker.update(bboxes)
        
        # Slightly move the box
        bboxes_2 = [(105, 105, 205, 205)]
        track_ids_2 = tracker.update(bboxes_2)
        
        assert track_ids_2[0] == track_ids_1[0]  # Same ID


class TestTrackedPerson:
    
    def test_tracked_person_creation(self):
        person = TrackedPerson(track_id=1, initial_bbox=(100, 100, 200, 200))
        assert person.track_id == 1
        assert person.bbox == (100, 100, 200, 200)
        assert person.lost_frames == 0
        assert len(person.position_history) == 1
    
    def test_update_bbox(self):
        person = TrackedPerson(track_id=1, initial_bbox=(100, 100, 200, 200))
        person.update_bbox((110, 110, 210, 210))
        assert person.bbox == (110, 110, 210, 210)
        assert person.lost_frames == 0
        assert len(person.position_history) == 2
    
    def test_mark_lost(self):
        person = TrackedPerson(track_id=1, initial_bbox=(100, 100, 200, 200))
        person.mark_lost()
        person.mark_lost()
        assert person.lost_frames == 2
    
    def test_movement_speed(self):
        person = TrackedPerson(track_id=1, initial_bbox=(100, 100, 200, 200))
        person.update_bbox((150, 150, 250, 250))
        speed = person.get_movement_speed()
        assert speed > 0
        assert speed == pytest.approx(70.71, rel=0.1)
    
    def test_compliance_history(self):
        person = TrackedPerson(track_id=1, initial_bbox=(100, 100, 200, 200))
        person.add_compliance_status(compliant=True, score=1.0)
        person.add_compliance_status(compliant=False, score=0.5)
        assert len(person.compliance_history) == 2
