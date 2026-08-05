"""
Construction Site Safety AI - Utility Functions
Helper functions for video processing, geometry, and visualization.
"""
import cv2
import numpy as np
from typing import Tuple, List, Optional
import logging

logger = logging.getLogger(__name__)


def create_video_writer(output_path: str, fps: float = 30.0, 
                        frame_size: Tuple[int, int] = (1280, 720)) -> cv2.VideoWriter:
    """
    Create a VideoWriter for saving annotated video output.
    
    Args:
        output_path: Path to output video file
        fps: Frames per second
        frame_size: (width, height) of frames
        
    Returns:
        cv2.VideoWriter instance
    """
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(output_path, fourcc, fps, frame_size)
    
    if not writer.isOpened():
        logger.error(f"Failed to create video writer for: {output_path}")
        raise IOError(f"Cannot create video file: {output_path}")
    
    logger.info(f"Video writer created: {output_path} ({frame_size[0]}x{frame_size[1]} @ {fps}fps)")
    return writer


def overlay_transparent(background: np.ndarray, overlay: np.ndarray,
                       x: int, y: int, overlay_size: Tuple[int, int] = None) -> np.ndarray:
    """
    Overlay a transparent image onto a background frame.
    
    Args:
        background: Background frame (BGR or BGRA)
        overlay: Overlay image (BGRA with alpha channel)
        x: X coordinate for overlay placement
        y: Y coordinate for overlay placement
        overlay_size: (width, height) to resize overlay
        
    Returns:
        Combined frame
    """
    if overlay_size is not None:
        overlay = cv2.resize(overlay, overlay_size, interpolation=cv2.INTER_AREA)
    
    h, w = overlay.shape[:2]
    
    # Ensure overlay fits within the frame
    if x < 0:
        x = 0
    if y < 0:
        y = 0
    if x + w > background.shape[1]:
        w = background.shape[1] - x
    if y + h > background.shape[0]:
        h = background.shape[0] - y
    
    if w <= 0 or h <= 0:
        return background
    
    # Handle alpha channel
    if overlay.shape[2] == 4:
        overlay_img = overlay[:h, :w, :3]
        alpha = overlay[:h, :w, 3] / 255.0
        alpha = np.dstack([alpha, alpha, alpha])
        bg_region = background[y:y+h, x:x+w, :3]
        background[y:y+h, x:x+w, :3] = (overlay_img * alpha + bg_region * (1 - alpha)).astype(np.uint8)
    else:
        background[y:y+h, x:x+w, :3] = overlay[:h, :w, :3]
    
    return background


def resize_frame(frame: np.ndarray, target_size: Tuple[int, int] = (640, 480)) -> np.ndarray:
    """
    Resize a frame maintaining aspect ratio with padding.
    
    Args:
        frame: Input frame
        target_size: (width, height) target size
        
    Returns:
        Resized frame
    """
    h, w = frame.shape[:2]
    target_w, target_h = target_size
    
    # Calculate aspect ratio
    aspect = w / h
    if target_w / target_h > aspect:
        new_h = target_h
        new_w = int(new_h * aspect)
    else:
        new_w = target_w
        new_h = int(new_w / aspect)
    
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    # Add padding if needed
    if new_w != target_w or new_h != target_h:
        padded = np.zeros((target_h, target_w, 3), dtype=np.uint8)
        padded[(target_h - new_h) // 2:(target_h - new_h) // 2 + new_h,
               (target_w - new_w) // 2:(target_w - new_w) // 2 + new_w] = resized
        return padded
    
    return resized


def calculate_iou(box1: Tuple[int, int, int, int],
                  box2: Tuple[int, int, int, int]) -> float:
    """
    Calculate Intersection over Union between two bounding boxes.
    
    Args:
        box1: (x1, y1, x2, y2)
        box2: (x1, y1, x2, y2)
        
    Returns:
        IoU score (0.0 to 1.0)
    """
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


def get_video_info(video_path: str) -> dict:
    """
    Get video file information.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Dictionary with video properties
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        raise IOError(f"Cannot open video file: {video_path}")
    
    info = {
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "duration_seconds": int(cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)),
        "codec": int(cap.get(cv2.CAP_PROP_FOURCC)),
    }
    
    cap.release()
    return info


def create_blank_image(width: int = 1280, height: int = 720,
                       color: Tuple[int, int, int] = (45, 45, 45)) -> np.ndarray:
    """Create a blank image with specified dimensions and background color."""
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:] = color
    return img


def draw_text_with_background(frame: np.ndarray, text: str, position: Tuple[int, int],
                               font_scale: float = 0.6, color: Tuple[int, int, int] = (255, 255, 255),
                               bg_color: Tuple[int, int, int] = (0, 0, 0),
                               thickness: int = 1) -> np.ndarray:
    """
    Draw text with a background rectangle on a frame.
    
    Args:
        frame: Input frame
        text: Text to draw
        position: (x, y) bottom-left position
        font_scale: Font scale
        color: Text color (BGR)
        bg_color: Background color (BGR)
        thickness: Text thickness
        
    Returns:
        Annotated frame
    """
    x, y = position
    (w, h), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
    
    # Draw background rectangle
    cv2.rectangle(frame, (x - 5, y - h - 5), (x + w + 5, y + baseline + 5), bg_color, -1)
    
    # Draw text
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)
    
    return frame


def blend_frames(frame1: np.ndarray, frame2: np.ndarray, alpha: float = 0.7) -> np.ndarray:
    """
    Blend two frames with alpha compositing.
    
    Args:
        frame1: Background frame
        frame2: Overlay frame
        alpha: Transparency of frame1 (0.0 to 1.0)
        
    Returns:
        Blended frame
    """
    beta = 1.0 - alpha
    return cv2.addWeighted(frame1, alpha, frame2, beta, 0)
