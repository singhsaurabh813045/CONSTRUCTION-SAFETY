"""Tests for the video utils module."""
import pytest
import numpy as np
import sys
import os
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.video_utils import (
    create_video_writer, resize_frame, calculate_iou,
    create_blank_image, draw_text_with_background, blend_frames,
    overlay_transparent
)


class TestVideoUtils:
    
    def test_create_blank_image(self):
        img = create_blank_image(640, 480, (255, 255, 255))
        assert img.shape == (480, 640, 3)
        assert img[0, 0, 0] == 255
    
    def test_resize_frame(self):
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        resized = resize_frame(frame, (640, 480))
        assert resized.shape[0] == 480
        assert resized.shape[1] == 640
    
    def test_calculate_iou_perfect_overlap(self):
        box1 = (0, 0, 100, 100)
        box2 = (0, 0, 100, 100)
        iou = calculate_iou(box1, box2)
        assert iou == 1.0
    
    def test_calculate_iou_no_overlap(self):
        box1 = (0, 0, 100, 100)
        box2 = (200, 200, 300, 300)
        iou = calculate_iou(box1, box2)
        assert iou == 0.0
    
    def test_calculate_iou_partial_overlap(self):
        box1 = (0, 0, 100, 100)
        box2 = (50, 50, 150, 150)
        iou = calculate_iou(box1, box2)
        assert 0.0 < iou < 1.0
    
    def test_blend_frames(self):
        frame1 = np.zeros((480, 640, 3), dtype=np.uint8)
        frame1[:] = (255, 0, 0)
        frame2 = np.zeros((480, 640, 3), dtype=np.uint8)
        frame2[:] = (0, 0, 255)
        blended = blend_frames(frame1, frame2, alpha=0.5)
        assert blended[0, 0, 0] != 255  # Should be blended
    
    def test_draw_text_with_background(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        result = draw_text_with_background(frame, "Test", (50, 50))
        assert result is not None
        assert result.shape == frame.shape
