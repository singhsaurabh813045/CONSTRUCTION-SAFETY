"""
Construction Site Safety AI - Main Entry Point
Coordinates all modules for real-time safety monitoring.
"""
import argparse
import cv2
import logging
import sys
import os
from pathlib import Path
from datetime import datetime

from config import config
from detection.safety_detector import SafetyDetector, FrameAnnotator
from tracking.tracker import SimpleTracker
from zones.zone_manager import ZoneManager, get_default_construction_zones
from alerting.alert_manager import AlertManager, AlertSeverity
from utils.video_processor import VideoProcessor
from reporting.report_generator import ReportGenerator
from utils.video_utils import create_video_writer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.get_log_path("safety_monitor.log"))
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(description="Construction Site Safety AI Monitor")
    parser.add_argument("--source", type=str, default="0",
                       help="Video source: file path, camera index (0,1,2...), or RTSP URL")
    parser.add_argument("--conf", type=float, default=0.5,
                       help="Confidence threshold for detection (default: 0.5)")
    parser.add_argument("--output", type=str, default=None,
                       help="Output video file path")
    parser.add_argument("--save-frames", action="store_true",
                       help="Save frames when alerts are triggered")
    parser.add_argument("--no-zones", action="store_true",
                       help="Disable zone-based monitoring")
    parser.add_argument("--model", type=str, default=None,
                       help="Path to custom YOLOv8 model")
    parser.add_argument("--save-json", action="store_true",
                       help="Save alerts to JSON after processing")
    parser.add_argument("--max-frames", type=int, default=None,
                       help="Maximum frames to process (for testing)")
    parser.add_argument("--web", action="store_true",
                       help="Launch Streamlit dashboard")
    
    args = parser.parse_args()
    
    # Launch web dashboard if requested
    if args.web:
        os.system(f"streamlit run src/dashboard/app.py")
        return
    
    # Initialize components
    logger.info("Initializing Construction Site Safety AI...")
    
    # Determine source
    if args.source.isdigit():
        source = int(args.source)
        logger.info(f"Using webcam source: {source}")
    else:
        source = args.source
        logger.info(f"Using video source: {source}")
    
    # Initialize detector
    model_path = args.model or config.get_model_path("yolov8n.pt")
    detector = SafetyDetector(model_path=model_path, conf_threshold=args.conf)
    
    # Initialize tracker
    tracker = SimpleTracker(max_lost=30, iou_threshold=0.3)
    
    # Initialize zone manager
    zone_manager = None if args.no_zones else ZoneManager()
    if zone_manager:
        for zone in get_default_construction_zones():
            zone_manager.add_zone(zone)
    
    # Initialize alert manager
    alert_manager = AlertManager()
    
    # Initialize report generator
    report_generator = ReportGenerator()
    
    # Initialize video processor
    processor = VideoProcessor(
        detector=detector,
        tracker=tracker,
        zone_manager=zone_manager,
        alert_manager=alert_manager
    )
    
    # Set output path
    output_path = args.output
    if output_path is None and source != 0:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(config.get_output_path(f"output_{timestamp}.mp4"))
    
    # Start processing
    logger.info(f"Starting safety monitoring...")
    logger.info(f"  Source: {source}")
    logger.info(f"  Confidence: {args.conf}")
    logger.info(f"  Output: {output_path or 'None'}")
    logger.info(f"  Zones: {'Enabled' if zone_manager else 'Disabled'}")
    logger.info(f"  Save frames: {args.save_frames}")
    
    frame_count = 0
    alert_count = 0
    
    try:
        for result in processor.process_video(
            source=source,
            output_path=output_path,
            save_frames=args.save_frames,
            max_frames=args.max_frames
        ):
            # Display frame
            cv2.imshow("Construction Safety Monitor", result.annotated_frame)
            cv2.putText(
                result.annotated_frame,
                f"FPS: {1000/result.processing_time_ms:.1f}" if result.processing_time_ms > 0 else "FPS: N/A",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )
            
            # Log alerts
            if result.alerts:
                alert_count += len(result.alerts)
                for alert in result.alerts:
                    logger.warning(f"Alert: [{alert.severity.value.upper()}] {alert.message}")
            
            # Log compliance periodically
            if frame_count % 30 == 0:
                persons = result.persons
                compliant = sum(1 for p in persons if p.is_compliant)
                non_compliant = len(persons) - compliant
                rate = compliant / len(persons) if persons else 0
                report_generator.log_compliance(len(persons), compliant, len(result.hazards))
                logger.info(f"Frame {frame_count}: Workers={len(persons)}, "
                          f"Compliant={compliant}, Non-compliant={non_compliant}, "
                          f"Rate={rate:.1%}")
            
            # Handle key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == 27:  # 'q' or ESC
                logger.info("Stopping by user request")
                break
            elif key == ord('s'):  # 's' for screenshot
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                screenshot_path = str(config.screenshots_dir / f"screenshot_{timestamp}.png")
                cv2.imwrite(screenshot_path, result.annotated_frame)
                logger.info(f"Screenshot saved: {screenshot_path}")
            
            frame_count += 1
    
    except KeyboardInterrupt:
        logger.info("Stopping by user interruption")
    except Exception as e:
        logger.error(f"Error during processing: {e}", exc_info=True)
    finally:
        cv2.destroyAllWindows()
        processor.stop()
        
        # Generate report
        if args.save_json or alert_count > 0:
            json_path = report_generator.generate_json_report()
            logger.info(f"Alerts saved to: {json_path}")
        
        daily_path = report_generator.generate_daily_report()
        logger.info(f"Daily report saved to: {daily_path}")
    
    logger.info(f"Processing complete. Total frames: {frame_count}, Total alerts: {alert_count}")


if __name__ == "__main__":
    main()
