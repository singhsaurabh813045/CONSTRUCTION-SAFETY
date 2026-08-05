"""
Construction Site Safety AI - Dashboard Module
Streamlit web interface for real-time monitoring and configuration.
"""
import streamlit as st
import cv2
import numpy as np
from PIL import Image
import pandas as pd
from datetime import datetime
import logging

from config import config
from detection.safety_detector import SafetyDetector, FrameAnnotator
from tracking.tracker import SimpleTracker
from zones.zone_manager import ZoneManager, get_default_construction_zones
from alerting.alert_manager import AlertManager, AlertSeverity, AlertType
from utils.video_processor import VideoProcessor
from reporting.report_generator import ReportGenerator

logger = logging.getLogger(__name__)


def main():
    """Main dashboard application."""
    st.set_page_config(
        page_title="SafetyAI - Construction Site Safety Monitor",
        page_icon="👷",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize session state
    if "detector" not in st.session_state:
        st.session_state.detector = None
    if "processor" not in st.session_state:
        st.session_state.processor = None
    if "zone_manager" not in st.session_state:
        st.session_state.zone_manager = None
    if "alert_manager" not in st.session_state:
        st.session_state.alert_manager = None
    if "report_generator" not in st.session_state:
        st.session_state.report_generator = None
    if "is_running" not in st.session_state:
        st.session_state.is_running = False
    
    # Sidebar configuration
    with st.sidebar:
        st.title("🛠️ Configuration")
        
        st.header("Model Settings")
        conf_threshold = st.slider("Confidence Threshold", 0.1, 1.0, 0.5, 0.05)
        
        st.header("Video Source")
        source_type = st.radio(
            "Source Type",
            ["Webcam", "Video File", "Sample Video"],
            index=0
        )
        
        if source_type == "Webcam":
            source = st.selectbox("Camera Index", [0, 1, 2], index=0)
        elif source_type == "Video File":
            uploaded_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov"])
            source = uploaded_file.name if uploaded_file else None
        else:
            source = 0
        
        st.header("Zone Configuration")
        use_default_zones = st.checkbox("Use Default Zones", value=True)
        
        st.header("Alert Settings")
        audio_enabled = st.checkbox("Enable Audio Alerts", value=True)
        save_screenshots = st.checkbox("Save Screenshots on Alerts", value=True)
        
        st.header("Actions")
        if st.button("Initialize System", type="primary"):
            with st.spinner("Initializing..."):
                st.session_state.detector = SafetyDetector(
                    model_path=config.get_model_path("yolov8n.pt"),
                    conf_threshold=conf_threshold
                )
                st.session_state.tracker = SimpleTracker()
                st.session_state.zone_manager = ZoneManager()
                
                if use_default_zones:
                    for zone in get_default_construction_zones():
                        st.session_state.zone_manager.add_zone(zone)
                
                st.session_state.alert_manager = AlertManager()
                st.session_state.report_generator = ReportGenerator()
                st.session_state.processor = VideoProcessor(
                    detector=st.session_state.detector,
                    tracker=st.session_state.tracker,
                    zone_manager=st.session_state.zone_manager,
                    alert_manager=st.session_state.alert_manager
                )
                st.success("System initialized successfully!")
        
        if st.button("Start Monitoring", type="primary", disabled=st.session_state.detector is None):
            st.session_state.is_running = True
        
        if st.button("Stop Monitoring", disabled=not st.session_state.is_running):
            st.session_state.is_running = False
    
    # Main content
    st.title("👷 Construction Site Safety Monitor")
    st.markdown("---")
    
    if st.session_state.detector is None:
        st.warning("Please initialize the system using the sidebar.")
        st.markdown("""
        ### SafetyAI - Real-Time PPE Compliance Monitoring
        
        This system uses computer vision to:
        - **Detect workers** in real-time using YOLOv8
        - **Verify PPE compliance** (helmets, safety vests, masks, gloves, goggles)
        - **Track workers** across frames with persistent IDs
        - **Monitor safety zones** with occupancy tracking
        - **Generate alerts** for safety violations
        - **Produce reports** for compliance auditing
        
        Configure the system using the sidebar and click **Initialize System** to begin.
        """)
        return
    
    # Statistics dashboard
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Frames Processed", st.session_state.get("frame_count", 0))
    with col2:
        alerts = st.session_state.alert_manager.alerts if st.session_state.alert_manager else []
        st.metric("Active Alerts", len(alerts))
    with col3:
        if st.session_state.alert_manager:
            summary = st.session_state.alert_manager.generate_alert_summary()
            st.metric("Total Incidents", summary["total"])
    with col4:
        st.metric("System FPS", f"{st.session_state.processor.fps:.1f}" if st.session_state.processor else "N/A")
    
    st.markdown("---")
    
    # Video display
    video_placeholder = st.empty()
    alerts_placeholder = st.empty()
    
    if st.button("Run Detection"):
        with st.spinner("Processing..."):
            frame_count = 0
            stats_placeholder = st.empty()
            
            for result in st.session_state.processor.process_video(
                source=source,
                save_frames=save_screenshots,
                max_frames=100  # Process 100 frames for demo
            ):
                # Display annotated frame
                img = cv2.cvtColor(result.annotated_frame, cv2.COLOR_BGR2RGB)
                img_pil = Image.fromarray(img)
                video_placeholder.image(img_pil, caption=f"Frame {result.frame_number}", use_column_width=True)
                
                # Display alerts
                if result.alerts:
                    with alerts_placeholder.container():
                        for alert in result.alerts:
                            if alert.severity == AlertSeverity.HIGH or alert.severity == AlertSeverity.CRITICAL:
                                st.error(f"🚨 [{alert.severity.value.upper()}] {alert.message}")
                            elif alert.severity == AlertSeverity.MEDIUM:
                                st.warning(f"⚠️ [{alert.severity.value.upper()}] {alert.message}")
                            else:
                                st.info(f"ℹ️ [{alert.severity.value.upper()}] {alert.message}")
                
                # Update stats
                with stats_placeholder.container():
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Workers Detected", len(result.persons))
                    with col2:
                        compliant = sum(1 for p in result.persons if p.is_compliant)
                        st.metric("Compliant", compliant)
                    with col3:
                        non_compliant = sum(1 for p in result.persons if not p.is_compliant)
                        st.metric("Non-Compliant", non_compliant, delta_color="inverse")
                
                frame_count = result.frame_number
            
            st.session_state.frame_count = frame_count
    
    # Reports section
    st.markdown("---")
    with st.expander("📊 Reports & Analytics"):
        if st.session_state.report_generator:
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Generate Daily Report"):
                    report_path = st.session_state.report_generator.generate_daily_report()
                    st.success(f"Report saved to: {report_path}")
            
            with col2:
                if st.button("Generate JSON Report"):
                    report_path = st.session_state.report_generator.generate_json_report()
                    st.success(f"Report saved to: {report_path}")
            
            if st.button("Show Statistics"):
                stats = st.session_state.report_generator.get_statistics(days=7)
                st.json(stats)


if __name__ == "__main__":
    main()
