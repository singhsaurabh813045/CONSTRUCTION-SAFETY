"""
Construction Site Safety AI - Object Tracking Module
Handles worker tracking using SORT/DeepSORT algorithms.
"""
import numpy as np
from typing import List, Tuple, Optional
from collections import OrderedDict
import logging

logger = logging.getLogger(__name__)


class SimpleTracker:
    """
    Simple tracker for assigning persistent IDs to detected persons.
    Uses IoU-based matching for tracking across frames.
    """
    
    def __init__(self, max_lost: int = 30, iou_threshold: float = 0.3):
        self.max_lost = max_lost
        self.iou_threshold = iou_threshold
        self.tracks = OrderedDict()
        self.next_id = 0
    
    def update(self, detections: List[Tuple[int, int, int, int]]) -> List[int]:
        """
        Update tracker with new detections.
        
        Args:
            detections: List of bounding boxes (x1, y1, x2, y2)
            
        Returns:
            List of track IDs corresponding to each detection
        """
        if len(detections) == 0:
            self._remove_lost_tracks()
            return []
        
        if len(self.tracks) == 0:
            track_ids = []
            for det in detections:
                det_bbox = det.bbox if hasattr(det, 'bbox') else det
                track_id = self._create_track(det_bbox)
                track_ids.append(track_id)
            return track_ids
        
        # Compute IoU matrix between detections and existing tracks
        iou_matrix = self._compute_iou_matrix(detections)
        
        # Greedy matching
        matched_tracks = {}
        unmatched_detections = list(range(len(detections)))
        track_id_list = list(self.tracks.keys())
        unmatched_tracks = list(track_id_list)
        
        # Sort by IoU (highest first)
        matches = []
        for det_idx in range(len(detections)):
            for track_idx, track_id in enumerate(track_id_list):
                iou = iou_matrix[det_idx][track_idx]
                if iou > self.iou_threshold:
                    matches.append((iou, det_idx, track_id))
        
        matches.sort(reverse=True)
        
        for iou, det_idx, track_id in matches:
            if det_idx not in unmatched_detections or track_id not in unmatched_tracks:
                continue
            matched_tracks[det_idx] = track_id
            unmatched_detections.remove(det_idx)
            unmatched_tracks.remove(track_id)
            # Update track
            self.tracks[track_id]["bbox"] = detections[det_idx].bbox if hasattr(detections[det_idx], 'bbox') else detections[det_idx]
            self.tracks[track_id]["lost_frames"] = 0
        
        # Assign new IDs to unmatched detections
        track_ids = []
        for det_idx in range(len(detections)):
            if det_idx in matched_tracks:
                track_ids.append(matched_tracks[det_idx])
            else:
                track_id = self._create_track(
                    detections[det_idx].bbox if hasattr(detections[det_idx], 'bbox') else detections[det_idx]
                )
                track_ids.append(track_id)
        
        # Update lost frames for unmatched tracks
        for track_id in unmatched_tracks:
            self.tracks[track_id]["lost_frames"] += 1
        
        self._remove_lost_tracks()
        
        return track_ids
    
    def _create_track(self, bbox: Tuple[int, int, int, int]) -> int:
        """Create a new track and return its ID."""
        track_id = self.next_id
        self.next_id += 1
        self.tracks[track_id] = {
            "bbox": bbox,
            "lost_frames": 0,
            "created_at": self.next_id
        }
        return track_id
    
    def _remove_lost_tracks(self):
        """Remove tracks that have been lost for too long."""
        to_remove = [
            tid for tid, data in self.tracks.items()
            if data["lost_frames"] >= self.max_lost
        ]
        for tid in to_remove:
            del self.tracks[tid]
    
    def _compute_iou_matrix(self, detections: List) -> np.ndarray:
        """Compute IoU matrix between detections and tracks."""
        matrix = np.zeros((len(detections), len(self.tracks)))
        
        for i, det in enumerate(detections):
            det_bbox = det.bbox if hasattr(det, 'bbox') else det
            for j, (track_id, track_data) in enumerate(self.tracks.items()):
                matrix[i][j] = self._compute_iou(det_bbox, track_data["bbox"])
        
        return matrix
    
    @staticmethod
    def _compute_iou(box1: Tuple, box2: Tuple) -> float:
        """Compute Intersection over Union between two bounding boxes."""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        xi1 = max(x1_1, x1_2)
        yi1 = max(y1_1, y1_2)
        xi2 = min(x2_1, x2_2)
        yi2 = min(y2_1, y2_2)
        
        inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
        
        box1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
        box2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
        
        union_area = box1_area + box2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area


class TrackedPerson:
    """Represents a tracked person across frames."""
    
    def __init__(self, track_id: int, initial_bbox: Tuple[int, int, int, int]):
        self.track_id = track_id
        self.bbox = initial_bbox
        self.lost_frames = 0
        self.ppe_status_history = []
        self.position_history = [((initial_bbox[0] + initial_bbox[2]) / 2,
                                  (initial_bbox[1] + initial_bbox[3]) / 2)]
        self.compliance_history = []
    
    def update_bbox(self, bbox: Tuple[int, int, int, int]):
        """Update the person's bounding box."""
        self.bbox = bbox
        center = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
        self.position_history.append(center)
        if len(self.position_history) > 10:
            self.position_history.pop(0)
        self.lost_frames = 0
    
    def mark_lost(self):
        """Mark this person as lost for one frame."""
        self.lost_frames += 1
    
    def add_compliance_status(self, compliant: bool, score: float):
        """Add compliance status to history."""
        self.compliance_history.append({
            "compliant": compliant,
            "score": score,
            "timestamp": len(self.ppe_status_history)
        })
        if len(self.compliance_history) > 30:
            self.compliance_history.pop(0)
    
    def get_movement_speed(self) -> float:
        """Calculate approximate movement speed (pixels per frame)."""
        if len(self.position_history) < 2:
            return 0.0
        
        p1 = self.position_history[-2]
        p2 = self.position_history[-1]
        return np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)
