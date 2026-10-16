"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Dynamic Geometry & Coordinate Denormalization (coord_utils.py)

Solves Failure Mode #3: Hardcoded Pixel Coordinates
Enables resolution-agnostic zone mapping (720p, 1080p, 4K, or mobile cams)
by maintaining normalized coordinates [0.0, 1.0] and scaling dynamically.
"""

import json
import numpy as np
from typing import List, Tuple, Dict, Any


def load_config(config_path: str = "config.json") -> Dict[str, Any]:
    """Loads system configuration from JSON."""
    with open(config_path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def denormalize_polygon(norm_polygon: List[List[float]], frame_w: int, frame_h: int) -> np.ndarray:
    """
    Converts a normalized polygon [[x_norm, y_norm], ...] to pixel space [[x_px, y_px], ...]
    based on the current frame's resolution.

    Args:
        norm_polygon: List of [x, y] coordinates where 0.0 <= x, y <= 1.0
        frame_w: Frame width in pixels (e.g., 1920, 1280)
        frame_h: Frame height in pixels (e.g., 1080, 720)

    Returns:
        np.ndarray of shape (N, 2) with dtype np.int32, ready for OpenCV functions:
        cv2.polylines, cv2.pointPolygonTest, cv2.fillPoly.
    """
    pixel_points = []
    for pt in norm_polygon:
        x_px = int(np.clip(pt[0], 0.0, 1.0) * frame_w)
        y_px = int(np.clip(pt[1], 0.0, 1.0) * frame_h)
        pixel_points.append([x_px, y_px])

    return np.array(pixel_points, dtype=np.int32)


def normalize_point(x_px: int, y_px: int, frame_w: int, frame_h: int) -> Tuple[float, float]:
    """Converts a clicked pixel point to normalized coordinates [0.0, 1.0]."""
    norm_x = round(float(np.clip(x_px / float(max(1, frame_w)), 0.0, 1.0)), 4)
    norm_y = round(float(np.clip(y_px / float(max(1, frame_h)), 0.0, 1.0)), 4)
    return norm_x, norm_y
