"""Image ML service (stub for future integration)."""
from __future__ import annotations

from typing import Any, Dict

from src.main.app.utils.utils import get_logger

logger = get_logger("image_ml_service")


def analyze_image(image_bytes: bytes) -> Dict[str, Any]:
    """Analyze image (stub).
    
    Args:
        image_bytes: Image data
        
    Returns:
        Analysis result
    """
    logger.info(f"Image analysis requested (stub), size={len(image_bytes)} bytes")
    
    # Stub implementation
    return {
        "objects_detected": [],
        "labels": [],
        "confidence": 0.0,
        "note": "Stub implementation - integrate real computer vision model here"
    }


def extract_chart_data(image_bytes: bytes) -> Dict[str, Any]:
    """Extract data from chart image (stub).
    
    Args:
        image_bytes: Chart image data
        
    Returns:
        Extracted data
    """
    logger.info(f"Chart data extraction requested (stub), size={len(image_bytes)} bytes")
    
    # Stub implementation
    return {
        "chart_type": "unknown",
        "data_points": [],
        "note": "Stub implementation - integrate chart OCR/extraction model here"
    }
