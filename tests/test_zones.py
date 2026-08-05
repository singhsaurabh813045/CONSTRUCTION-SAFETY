"""Tests for the zone manager module."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from zones.zone_manager import ZoneManager, Zone, ZoneType, get_default_construction_zones


class TestZone:
    
    def test_zone_creation(self):
        zone = Zone(
            id="safe_1",
            name="Safe Zone A",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            zone_type=ZoneType.SAFE,
            max_occupancy=5
        )
        assert zone.id == "safe_1"
        assert zone.name == "Safe Zone A"
        assert zone.zone_type == ZoneType.SAFE
        assert zone.max_occupancy == 5
        assert zone.allowed_roles == ["worker", "supervisor", "manager"]


class TestZoneManager:
    
    def test_add_zone(self):
        manager = ZoneManager()
        zone = Zone(
            id="test_1",
            name="Test Zone",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            zone_type=ZoneType.SAFE
        )
        manager.add_zone(zone)
        assert len(manager.zones) == 1
        assert "test_1" in manager.zones
    
    def test_point_in_zone(self):
        manager = ZoneManager()
        assert manager._is_point_in_zone((50, 50), [(0, 0), (100, 0), (100, 100), (0, 100)])
        assert not manager._is_point_in_zone((150, 150), [(0, 0), (100, 0), (100, 100), (0, 100)])
    
    def test_occupancy_tracking(self):
        manager = ZoneManager()
        zone = Zone(
            id="zone1",
            name="Zone 1",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            zone_type=ZoneType.SAFE,
            max_occupancy=2
        )
        manager.add_zone(zone)
        manager.update_occupancy({"1": (50, 50), "2": (150, 150)})
        assert len(manager.zone_occupancy["zone1"]) == 1
    
    def test_overcrowding_violation(self):
        manager = ZoneManager()
        zone = Zone(
            id="zone1",
            name="Zone 1",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            zone_type=ZoneType.SAFE,
            max_occupancy=2
        )
        manager.add_zone(zone)
        manager.update_occupancy({"1": (10, 10), "2": (20, 20), "3": (30, 30)})
        violations = manager.check_violations()
        assert len(violations) == 1
        assert violations[0]["type"] == "ZONE_OVERCROWDING"
    
    def test_restricted_zone_violation(self):
        manager = ZoneManager()
        zone = Zone(
            id="zone1",
            name="Restricted",
            polygon=[(0, 0), (100, 0), (100, 100), (0, 100)],
            zone_type=ZoneType.RESTRICTED
        )
        manager.add_zone(zone)
        manager.update_occupancy({"1": (50, 50)})
        violations = manager.check_violations()
        assert len(violations) == 1
        assert violations[0]["type"] == "UNAUTHORIZED_ACCESS"
    
    def test_default_construction_zones(self):
        zones = get_default_construction_zones()
        assert len(zones) == 4
        assert any(z.zone_type == ZoneType.SAFE for z in zones)
        assert any(z.zone_type == ZoneType.HIGH_RISK for z in zones)
        assert any(z.zone_type == ZoneType.RESTRICTED for z in zones)
        assert any(z.zone_type == ZoneType.MODERATE_RISK for z in zones)
