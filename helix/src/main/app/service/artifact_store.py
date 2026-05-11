"""Artifact store for model persistence."""
from __future__ import annotations

import json
import pickle
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from src.main.app.utils.errors import DataNotFound
from src.main.app.utils.utils import get_logger

logger = get_logger("artifact_store")


class ArtifactStore:
    """Filesystem-based artifact store for models."""
    
    def __init__(self, base_path: Optional[Path] = None):
        """Initialize artifact store.
        
        Args:
            base_path: Base directory for artifacts (default: app/artifacts/)
        """
        if base_path is None:
            # Default to app/artifacts/
            app_dir = Path(__file__).parent.parent
            base_path = app_dir / "artifacts"
        
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Artifact store initialized at {self.base_path}")
    
    def _get_artifact_dir(self, model_id: str, artifact_id: str) -> Path:
        """Get directory for a specific artifact."""
        return self.base_path / model_id / artifact_id
    
    def save_artifact(
        self,
        model_id: str,
        model_obj: Any,
        meta: Dict[str, Any],
        artifact_id: Optional[str] = None
    ) -> str:
        """Save a model artifact.
        
        Args:
            model_id: Model identifier (e.g., "meridian", "robyn")
            model_obj: Model object to pickle
            meta: Metadata dict (must include: series_id, frequency, created_at, etc.)
            artifact_id: Optional artifact ID (generated if not provided)
            
        Returns:
            artifact_id
        """
        if artifact_id is None:
            artifact_id = str(uuid.uuid4())
        
        artifact_dir = self._get_artifact_dir(model_id, artifact_id)
        artifact_dir.mkdir(parents=True, exist_ok=True)
        
        # Save model object
        model_path = artifact_dir / "model.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(model_obj, f)
        
        # Enrich metadata
        meta_enriched = {
            **meta,
            "artifact_id": artifact_id,
            "model_id": model_id,
            "saved_at": datetime.utcnow().isoformat(),
        }
        
        # Save metadata
        meta_path = artifact_dir / "meta.json"
        with open(meta_path, 'w') as f:
            json.dump(meta_enriched, f, indent=2, default=str)
        
        logger.info(f"Saved artifact {artifact_id} for model {model_id}")
        return artifact_id
    
    def load_artifact(self, model_id: str, artifact_id: str) -> tuple[Any, Dict[str, Any]]:
        """Load a model artifact.
        
        Args:
            model_id: Model identifier
            artifact_id: Artifact ID
            
        Returns:
            Tuple of (model_obj, metadata)
            
        Raises:
            DataNotFound: If artifact doesn't exist
        """
        artifact_dir = self._get_artifact_dir(model_id, artifact_id)
        
        if not artifact_dir.exists():
            raise DataNotFound(f"Artifact {artifact_id} not found for model {model_id}")
        
        # Load model
        model_path = artifact_dir / "model.pkl"
        if not model_path.exists():
            raise DataNotFound(f"Model file not found in artifact {artifact_id}")
        
        with open(model_path, 'rb') as f:
            model_obj = pickle.load(f)
        
        # Load metadata
        meta_path = artifact_dir / "meta.json"
        if meta_path.exists():
            with open(meta_path, 'r') as f:
                meta = json.load(f)
        else:
            meta = {}
        
        logger.info(f"Loaded artifact {artifact_id} for model {model_id}")
        return model_obj, meta
    
    def latest_artifact(self, model_id: str, series_id: Optional[str] = None, frequency: Optional[str] = None) -> Optional[str]:
        """Get the latest artifact ID for a model.
        
        Args:
            model_id: Model identifier
            series_id: Optional series ID filter
            frequency: Optional frequency filter
            
        Returns:
            Latest artifact_id or None if not found
        """
        model_dir = self.base_path / model_id
        
        if not model_dir.exists():
            return None
        
        # Find all artifacts
        artifacts = []
        for artifact_dir in model_dir.iterdir():
            if not artifact_dir.is_dir():
                continue
            
            meta_path = artifact_dir / "meta.json"
            if not meta_path.exists():
                continue
            
            with open(meta_path, 'r') as f:
                meta = json.load(f)
            
            # Apply filters
            if series_id and meta.get("series_id") != series_id:
                continue
            if frequency and meta.get("frequency") != frequency:
                continue
            
            artifacts.append((artifact_dir.name, meta.get("saved_at", "")))
        
        if not artifacts:
            return None
        
        # Sort by saved_at and return latest
        artifacts.sort(key=lambda x: x[1], reverse=True)
        return artifacts[0][0]
    
    def list_artifacts(self, model_id: str) -> list[Dict[str, Any]]:
        """List all artifacts for a model.
        
        Args:
            model_id: Model identifier
            
        Returns:
            List of metadata dicts
        """
        model_dir = self.base_path / model_id
        
        if not model_dir.exists():
            return []
        
        artifacts = []
        for artifact_dir in model_dir.iterdir():
            if not artifact_dir.is_dir():
                continue
            
            meta_path = artifact_dir / "meta.json"
            if meta_path.exists():
                with open(meta_path, 'r') as f:
                    meta = json.load(f)
                    artifacts.append(meta)
        
        return artifacts
    
    def delete_artifact(self, model_id: str, artifact_id: str) -> bool:
        """Delete an artifact.
        
        Args:
            model_id: Model identifier
            artifact_id: Artifact ID
            
        Returns:
            True if deleted, False if not found
        """
        artifact_dir = self._get_artifact_dir(model_id, artifact_id)
        
        if not artifact_dir.exists():
            return False
        
        shutil.rmtree(artifact_dir)
        logger.info(f"Deleted artifact {artifact_id} for model {model_id}")
        return True


# Global instance
_artifact_store: Optional[ArtifactStore] = None


def get_artifact_store() -> ArtifactStore:
    """Get global artifact store instance."""
    global _artifact_store
    if _artifact_store is None:
        _artifact_store = ArtifactStore()
    return _artifact_store
