"""Tests for the alert manager module."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from alerting.alert_manager import AlertManager, Alert, AlertType, AlertSeverity


class TestAlert:
    
    def test_alert_creation(self):
        alert = Alert(
            alert_id="ALT-001",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.HIGH,
            message="Missing helmet",
            description="Worker missing helmet",
            timestamp="2026-08-05T10:00:00"
        )
        assert alert.alert_id == "ALT-001"
        assert alert.alert_type == AlertType.PPE_VIOLATION
        assert alert.severity == AlertSeverity.HIGH
        assert alert.acknowledged is False
    
    def test_alert_to_dict(self):
        alert = Alert(
            alert_id="ALT-001",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.MEDIUM,
            message="Missing vest",
            description="Worker missing safety vest",
            timestamp="2026-08-05T10:00:00"
        )
        d = alert.to_dict()
        assert d["alert_type"] == "ppe_violation"
        assert d["severity"] == "medium"
        assert d["message"] == "Missing vest"


class TestAlertManager:
    
    def test_initialization(self):
        manager = AlertManager()
        assert len(manager.alerts) == 0
        assert manager.cooldown_seconds == 5  # default
    
    def test_alert_id_generation(self):
        manager = AlertManager()
        id1 = manager._generate_alert_id()
        id2 = manager._generate_alert_id()
        assert id1 != id2
        assert id1.startswith("ALT-")
    
    def test_alert_cooldown(self):
        manager = AlertManager()
        manager.cooldown_seconds = 10
        assert manager._should_alert("test_type")
        assert not manager._should_alert("test_type")  # Within cooldown
    
    def test_acknowledge_alert(self):
        manager = AlertManager()
        alert = Alert(
            alert_id="ALT-001",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.HIGH,
            message="Test",
            description="Test desc",
            timestamp="2026-08-05T10:00:00"
        )
        manager.alerts.append(alert)
        manager.acknowledge_alert("ALT-001", "admin")
        assert alert.acknowledged is True
        assert alert.acknowledged_by == "admin"
        assert alert.acknowledged_at is not None
    
    def test_get_unacknowledged(self):
        manager = AlertManager()
        alert1 = Alert(
            alert_id="ALT-001",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.HIGH,
            message="Test 1",
            description="Desc 1",
            timestamp="2026-08-05T10:00:00"
        )
        alert2 = Alert(
            alert_id="ALT-002",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.MEDIUM,
            message="Test 2",
            description="Desc 2",
            timestamp="2026-08-05T10:01:00"
        )
        alert2.acknowledged = True
        
        manager.alerts = [alert1, alert2]
        unack = manager.get_unacknowledged_alerts()
        assert len(unack) == 1
        assert unack[0].alert_id == "ALT-001"
    
    def test_generate_summary(self):
        manager = AlertManager()
        alert1 = Alert(
            alert_id="ALT-001",
            alert_type=AlertType.PPE_VIOLATION,
            severity=AlertSeverity.HIGH,
            message="Test",
            description="Desc",
            timestamp="2026-08-05T10:00:00"
        )
        manager.alert_history = [alert1]
        
        summary = manager.generate_alert_summary()
        assert summary["total"] == 1
        assert summary["by_severity"]["high"] == 1
        assert summary["by_type"]["ppe_violation"] == 1
