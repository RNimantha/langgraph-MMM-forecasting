"""Document ML service (stub for future integration)."""
from __future__ import annotations

from typing import Any, Dict, List

from src.main.app.utils.utils import get_logger

logger = get_logger("doc_ml_service")


def classify_document(text: str) -> Dict[str, Any]:
    """Classify document (stub).
    
    Args:
        text: Document text
        
    Returns:
        Classification result
    """
    logger.info("Document classification requested (stub)")
    
    # Stub implementation
    return {
        "classification": "forecast_request",
        "confidence": 0.95,
        "entities": [],
        "note": "Stub implementation - integrate real NLP model here"
    }


def extract_entities(text: str) -> List[Dict[str, Any]]:
    """Extract entities from text (stub).
    
    Args:
        text: Input text
        
    Returns:
        List of entities
    """
    logger.info("Entity extraction requested (stub)")
    
    # Stub implementation
    return [
        {
            "text": "example",
            "type": "PRODUCT",
            "start": 0,
            "end": 7,
            "note": "Stub implementation - integrate real NER model here"
        }
    ]
