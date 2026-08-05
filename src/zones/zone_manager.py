"""
Construction Site Safety AI - Zone Management Module
Handles safety zone definition, occupancy tracking, and boundary violation detection.
"""
import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ZoneType(Enum):
    """Type of safety zone."""
    SAFE = "safe"
    MODERATE_RISK = "moderate_risk"
    HIGH_RISK = "high_risk"
    RESTRICTED = "restricted"


@dataclass
class Zone:
    """Defines a safety zone on the construction site."""
    id: str
    name: str
    polygon: List[Tuple[int, int]]  # List of (x, y) vertices
    zone_type: ZoneType
    max_occupancy: int = 5
    allowed_roles: List[str] = None  # e.g., ["worker", "supervisor"]
    
    def __post_init__(self):
        if self.allowed_roles is None:
            self.allowed_roles = ["worker", "supervisor", "manager"]


class ZoneManager:
    """
    Manages safety zones, tracks occupants, and detects violations.
    """
    
    def __init__(self):
        self.zones: Dict[str, Zone] = {}
        self.zone_occupancy: Dict[str, List[str]] = {}  # zone_id -> list of track_ids
    
    def add_zone(self, zone: Zone):
        """Add a zone to the manager."""
        self.zones[zone.id] = zone
        self.zone_occupancy[zone.id] = []
        logger.info(f"Zone added: {zone.name} (ID: {zone.id}, Type: {zone.zone_type.value})")
    
    def update_occupancy(self, track_positions: Dict[str, Tuple[int, int]]):
        """
        Update zone occupancy based on current person positions.
        
        Args:
            track_positions: Dict mapping track_id to (x, y) center position
        """
        for zone_id in self.zone_occupancy:
            self.zone_occupancy[zone_id] = []
        
        for track_id, position in track_positions.items():
            for zone_id, zone in self.zones.items():
                if self._is_point_in_zone(position, zone.polygon):
                    self.zone_occupancy[zone_id].append(track_id)
    
    def check_violations(self) -> List[Dict]:
        """Check for zone violations and return alerts."""
        violations = []
        
        for zone_id, zone in self.zones.items():
            current_occupancy = len(self.zone_occupancy.get(zone_id, []))
            
            # Check overcrowding
            if current_occupancy > zone.max_occupancy:
                violations.append({
                    "type": "ZONE_OVERCROWDING",
                    "zone_id": zone_id,
                    "zone_name": zone.name,
                    "severity": "HIGH",
                    "description": f"Zone '{zone.name}' overcrowded: {current_occupancy} workers "
                                 f"(max: {zone.max_occupancy})",
                    "occupancy": current_occupancy,
                    "max_occupancy": zone.max_occupancy
                })
            
            # Check restricted zone access
            if zone.zone_type == ZoneType.RESTRICTED and current_occupancy > 0:
                violations.append({
                    "type": "UNAUTHORIZED_ACCESS",
                    "zone_id": zone_id,
                    "zone_name": zone.name,
                    "severity": "HIGH",
                    "description": f"Unauthorized access to restricted zone '{zone.name}'",
                    "occupancy": current_occupancy,
                    "workers": self.zone_occupancy.get(zone_id, [])
                })
            
            # Check high-risk zone warnings
            if zone.zone_type == ZoneType.HIGH_RISK and current_occupancy > 0:
                violations.append({
                    "type": "HIGH_RISK_ZONE_ENTRY",
                    "zone_id": zone_id,
                    "zone_name": zone.name,
                    "severity": "MEDIUM",
                    "description": f"Worker entered high-risk zone '{zone.name}'",
                    "occupancy": current_occupancy
                })
        
        return violations
    
    @staticmethod
    def _is_point_in_zone(point: Tuple[int, int], polygon: List[Tuple[int, int]]) -> bool:
        """Check if a point is inside a polygon using ray casting algorithm."""
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def get_zone_heatmap(self) -> Dict[str, int]:
        """Get current occupancy for all zones."""
        return {
            zone.name: len(occupants)
            for zone, occupants in [
                (self.zones[zid], self.zone_occupancy.get(zid, []))
                for zid in self.zones
            ]
        }
    
    def draw_zones(self, frame, colors: Dict[ZoneType, Tuple[int, int, int]] = None):
        """Draw zone boundaries on a frame."""
        import cv2
        
        if colors is None:
            colors = {
                ZoneType.SAFE: (0, 255, 0),          # Green
                ZoneType.MODERATE_RISK: (0, 255, 255), # Yellow
                ZoneType.HIGH_RISK: (0, 165, 255),    # Orange
                ZoneType.RESTRICTED: (0, 0, 255),     # Red
            }
        
        for zone in self.zones.values():
            color = colors.get(zone.zone_type, (128, 128, 128))
            polygon = np.array(zone.polygon, np.int32)
            polygon = polygon.reshape((-1, 1, 2))
            
            cv2.polylines(frame, [polygon], isClosed=True, color=color, thickness=2)
            
            # Draw zone label
            label_pos = tuple(zone.polygon[0])
            cv2.putText(
                frame,
                f"{zone.name} ({len(self.zone_occupancy.get(zone.id, []))}/{zone.max_occupancy})",
                (label_pos[0], label_pos[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )
        
        return frame


# Predefined zone templates for common construction scenarios
def get_default_construction_zones() -> List[Zone]:
    """Get default safety zones for a construction site layout."""
    return [
        Zone(
            id="safe_zone_1",
            name="Safe Zone A",
            polygon=[(50, 50), (300, 50), (300, 200), (50, 200)],
            zone_type=ZoneType.SAFE,
            max_occupancy=10
        ),
        Zone(
            id="risk_zone_1",
            name="Excavation Area",
            polygon=[(400, 100), (700, 100), (700, 350), (400, 350)],
            zone_type=ZoneType.HIGH_RISK,
            max_occupancy=3
        ),
        Zone(
            id="restricted_zone_1",
            name="Heavy Machinery",
            polygon=[(800, 200), (1100, 200), (1100, 500), (800, 500)],
            zone_type=ZoneType.RESTRICTED,
            max_occupancy=0
        ),
        Zone(
            id="moderate_zone_1",
            name="Material Storage",
            polygon=[(200, 400), (500, 400), (500, 650), (200, 650)],
            zone_type=ZoneType.MODERATE_RISK,
            max_occupancy=5
        ),
    ]
