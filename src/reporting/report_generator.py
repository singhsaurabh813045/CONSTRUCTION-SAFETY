"""
Construction Site Safety AI - Reporting Module
Generates daily, weekly, and monthly safety reports from alert and detection data.
"""
import csv
import json
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import asdict
from pathlib import Path
import pandas as pd

from config import config
from alerting.alert_manager import Alert, AlertSeverity, AlertType

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generates safety compliance reports in multiple formats.
    """
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(config.get_output_path("safety_reports.db"))
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database for report storage."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                description TEXT,
                timestamp TEXT NOT NULL,
                bbox TEXT,
                worker_id INTEGER,
                frame_number INTEGER,
                image_path TEXT,
                acknowledged INTEGER DEFAULT 0,
                acknowledged_by TEXT,
                acknowledged_at TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS compliance_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                total_workers INTEGER,
                compliant_workers INTEGER,
                non_compliant_workers INTEGER,
                violations INTEGER,
                compliance_rate REAL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS zone_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                zone_name TEXT NOT NULL,
                occupancy INTEGER,
                max_occupancy INTEGER,
                violation_type TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_path}")
    
    def log_alert(self, alert: Alert):
        """Log an alert to the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO alerts
            (alert_id, alert_type, severity, message, description, timestamp,
             bbox, worker_id, frame_number, image_path, acknowledged,
             acknowledged_by, acknowledged_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            alert.alert_id,
            alert.alert_type.value,
            alert.severity.value,
            alert.message,
            alert.description,
            alert.timestamp,
            str(alert.bbox) if alert.bbox else None,
            alert.worker_id,
            alert.frame_number,
            alert.image_path,
            1 if alert.acknowledged else 0,
            alert.acknowledged_by,
            alert.acknowledged_at
        ))
        
        conn.commit()
        conn.close()
    
    def log_compliance(self, total_workers: int, compliant: int, violations: int):
        """Log compliance data to the database."""
        non_compliant = total_workers - compliant
        rate = compliant / total_workers if total_workers > 0 else 0.0
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO compliance_logs
            (timestamp, total_workers, compliant_workers, non_compliant_workers, violations, compliance_rate)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            total_workers,
            compliant,
            non_compliant,
            violations,
            round(rate, 4)
        ))
        
        conn.commit()
        conn.close()
    
    def generate_daily_report(self, date: str = None) -> str:
        """
        Generate a daily safety report.
        
        Args:
            date: Date string (YYYY-MM-DD), defaults to today
            
        Returns:
            Path to the generated report file
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get alerts for the day
        cursor.execute('''
            SELECT alert_type, severity, COUNT(*) as count
            FROM alerts
            WHERE date(timestamp) = ?
            GROUP BY alert_type, severity
            ORDER BY count DESC
        ''', (date,))
        
        alert_summary = cursor.fetchall()
        
        # Get compliance data
        cursor.execute('''
            SELECT timestamp, total_workers, compliant_workers, 
                   non_compliant_workers, violations, compliance_rate
            FROM compliance_logs
            WHERE date(timestamp) = ?
            ORDER BY timestamp
        ''', (date,))
        
        compliance_data = cursor.fetchall()
        
        conn.close()
        
        # Generate CSV report
        report_path = config.get_report_path(f"daily_report_{date}.csv")
        
        with open(report_path, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow(["Daily Safety Report"])
            writer.writerow(["Date:", date])
            writer.writerow(["Generated:", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
            writer.writerow([])
            
            # Alert Summary
            writer.writerow(["Alert Summary"])
            writer.writerow(["Alert Type", "Severity", "Count"])
            for alert_type, severity, count in alert_summary:
                writer.writerow([alert_type, severity, count])
            writer.writerow([])
            
            # Compliance Data
            writer.writerow(["Compliance Log"])
            writer.writerow(["Timestamp", "Total Workers", "Compliant", "Non-Compliant", "Violations", "Compliance Rate"])
            for row in compliance_data:
                writer.writerow(row)
            writer.writerow([])
            
            # Summary Statistics
            total_alerts = sum(count for _, _, count in alert_summary)
            total_workers = sum(row[1] for row in compliance_data) if compliance_data else 0
            avg_compliance = (sum(row[5] for row in compliance_data) / len(compliance_data)) if compliance_data else 0
            
            writer.writerow(["Daily Summary"])
            writer.writerow(["Total Alerts:", total_alerts])
            writer.writerow(["Total Workers (frames):", total_workers])
            writer.writerow(["Average Compliance Rate:", f"{avg_compliance:.2%}"])
        
        logger.info(f"Daily report generated: {report_path}")
        return report_path
    
    def generate_json_report(self, output_path: str = None) -> str:
        """Generate a comprehensive JSON report."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT 100")
        alerts = cursor.fetchall()
        
        cursor.execute("SELECT * FROM compliance_logs ORDER BY timestamp DESC LIMIT 100")
        compliance = cursor.fetchall()
        
        conn.close()
        
        report = {
            "generated_at": datetime.now().isoformat(),
            "total_alerts": len(alerts),
            "recent_alerts": [
                {
                    "alert_id": row[0],
                    "type": row[1],
                    "severity": row[2],
                    "message": row[3],
                    "timestamp": row[6]
                }
                for row in alerts
            ],
            "compliance_history": [
                {
                    "timestamp": row[1],
                    "total_workers": row[2],
                    "compliant": row[3],
                    "non_compliant": row[4],
                    "violations": row[5],
                    "rate": row[6]
                }
                for row in compliance
            ]
        }
        
        output_path = output_path or config.get_report_path("full_report.json")
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"JSON report generated: {output_path}")
        return output_path
    
    def get_statistics(self, days: int = 7) -> Dict:
        """Get statistics for the last N days."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Alert statistics
        cursor.execute(f'''
            SELECT alert_type, COUNT(*) as count
            FROM alerts
            WHERE timestamp >= date('now', '-{days} days')
            GROUP BY alert_type
            ORDER BY count DESC
        ''')
        alert_stats = dict(cursor.fetchall())
        
        # Severity statistics
        cursor.execute(f'''
            SELECT severity, COUNT(*) as count
            FROM alerts
            WHERE timestamp >= date('now', '-{days} days')
            GROUP BY severity
        ''')
        severity_stats = dict(cursor.fetchall())
        
        # Compliance statistics
        cursor.execute(f'''
            SELECT AVG(compliance_rate) as avg_rate,
                   MAX(compliance_rate) as max_rate,
                   MIN(compliance_rate) as min_rate
            FROM compliance_logs
            WHERE timestamp >= date('now', '-{days} days')
        ''')
        compliance_stats = cursor.fetchone()
        
        conn.close()
        
        return {
            "period_days": days,
            "alerts_by_type": alert_stats,
            "alerts_by_severity": severity_stats,
            "compliance": {
                "average_rate": float(compliance_stats[0]) if compliance_stats[0] else 0,
                "max_rate": float(compliance_stats[1]) if compliance_stats[1] else 0,
                "min_rate": float(compliance_stats[2]) if compliance_stats[2] else 0,
            }
        }
