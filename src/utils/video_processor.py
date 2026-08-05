"""
Construction Site Safety AI - Video Processor Module
Handles video input/output, frame processing pipeline, and streaming.
"""
import cv2
import numpy as np
import logging
from typing import Optional, Tuple, Iterator, Callable
from dataclasses import dataclass
from datetime import datetime
import time

from config import config, VideoConfig
from utils.video_utils import create_video_writer, get_video_info, draw_text_with_background

logger = logging.getLogger(__name__)


@dataclass
class FrameResult:
    """Result of processing a single frame."""
    frame_number: int
    timestamp: float
    raw_frame: np.ndarray
    annotated_frame: np.ndarray
    detections: list
    persons: list
    hazards: list
    alerts: list
    processing_time_ms: float


class VideoProcessor:
    """
    Main video processing pipeline for construction site safety monitoring.
    """
    
    def __init__(self, detector, tracker=None, zone_manager=None, alert_manager=None):
        self.detector = detector
        self.tracker = tracker
        self.zone_manager = zone_manager
        self.alert_manager = alert_manager
        
        self.video_config = config.video
        self.is_processing = False
        self.frame_count = 0
        self.fps = 0.0
    
    def process_video(self, source: str, output_path: Optional[str] = None,
                      save_frames: bool = False,
                      callback: Optional[Callable] = None,
                      max_frames: Optional[int] = None) -> Iterator[FrameResult]:
        """
        Process a video file or webcam stream.
        
        Args:
            source: Video file path, camera index (0, 1, ...), or RTSP URL
            output_path: Path to save annotated video output
            save_frames: Whether to save individual frames
            callback: Optional callback for each FrameResult
            max_frames: Maximum frames to process
            
        Yields:
            FrameResult objects
        """
        self.is_processing = True
        self.frame_count = 0
        
        cap = self._open_source(source)
        if cap is None:
            raise IOError(f"Cannot open video source: {source}")
        
        # Get video info
        video_info = get_video_info(source) if source != 0 else {
            "width": self.video_config.frame_width,
            "height": self.video_config.frame_height,
            "fps": self.video_config.fps,
            "frame_count": -1,
        }
        
        self.fps = video_info.get("fps", 30.0)
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        logger.info(f"Processing video: {source} ({frame_width}x{frame_height} @ {self.fps}fps)")
        
        # Create output video writer
        writer = None
        if output_path:
            writer = create_video_writer(
                output_path,
                fps=self.fps,
                frame_size=(frame_width, frame_height)
            )
        
        try:
            while self.is_processing:
                ret, frame = cap.read()
                if not ret:
                    logger.info("End of video stream or cannot read frame")
                    break
                
                if max_frames is not None and self.frame_count >= max_frames:
                    logger.info(f"Reached max frames limit: {max_frames}")
                    break
                
                start_time = time.time()
                
                # Run detection
                detections = self.detector.detect(frame)
                
                # Check PPE compliance
                persons = self.detector.check_ppe_compliance(detections)
                
                # Update tracking
                if self.tracker:
                    track_positions = {}
                    for person in persons:
                        track_id = self.tracker.update([person.detection.bbox for person in persons])[0]
                        person.tracked_id = track_id
                        track_positions[str(track_id)] = person.detection.center
                    
                    # Update zone occupancy
                    if self.zone_manager:
                        self.zone_manager.update_occupancy(track_positions)
                        zone_violations = self.zone_manager.check_violations()
                        for zv in zone_violations:
                            logger.warning(f"Zone violation: {zv['description']}")
                
                # Detect hazards
                hazards = self.detector.detect_hazards(frame, detections)
                
                # Check and create alerts
                alerts = []
                if self.alert_manager:
                    alerts = self.alert_manager.check_and_create_alerts(
                        persons, hazards,
                        frame_number=self.frame_count,
                        save_screenshot=save_frames,
                        frame=frame
                    )
                
                processing_time = (time.time() - start_time) * 1000
                
                # Annotate frame
                annotated = self.detector.annotate_frame if hasattr(self.detector, 'annotate_frame') else None
                if annotated is None:
                    from detection.safety_detector import FrameAnnotator
                    annotated = FrameAnnotator.annotate_frame(frame, persons, hazards)
                
                if writer is not None:
                    writer.write(annotated)
                
                result = FrameResult(
                    frame_number=self.frame_count,
                    timestamp=self.frame_count / self.fps if self.fps > 0 else 0,
                    raw_frame=frame.copy(),
                    annotated_frame=annotated,
                    detections=detections,
                    persons=persons,
                    hazards=hazards,
                    alerts=alerts,
                    processing_time_ms=processing_time
                )
                
                if callback:
                    callback(result)
                
                yield result
                
                self.frame_count += 1
        
        finally:
            self.is_processing = False
            cap.release()
            if writer is not None:
                writer.release()
                logger.info(f"Output video saved: {output_path}")
    
    def _open_source(self, source):
        """Open a video source (file path, camera index, or URL)."""
        try:
            if isinstance(source, int) or (isinstance(source, str) and source.isdigit()):
                cap = cv2.VideoCapture(int(source))
            else:
                cap = cv2.VideoCapture(source)
            
            if not cap.isOpened():
                logger.error(f"Failed to open video source: {source}")
                return None
            
            return cap
        except Exception as e:
            logger.error(f"Error opening video source: {e}")
            return None
    
    def stop(self):
        """Stop the video processing."""
        self.is_processing = False
        logger.info("Video processing stopped by user")
    
    def get_processing_stats(self) -> dict:
        """Get current processing statistics."""
        return {
            "frames_processed": self.frame_count,
            "fps": self.fps,
            "is_processing": self.is_processing
        }
