"""Dataset store for MMM - in-memory registry with optional disk persistence."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
import uuid

import pandas as pd

from app.ml_model.data_reader import PreparedDataset
from src.main.app.utils.errors import DataNotFound
from src.main.app.utils.utils import get_logger

logger = get_logger("mmm_dataset_store")


class DatasetStore:
    """In-memory store for prepared datasets with optional disk persistence."""
    
    def __init__(self, artifacts_dir: str = "MM_model/artifacts"):
        self._datasets: Dict[str, PreparedDataset] = {}
        self.artifacts_dir = Path(artifacts_dir)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Dataset store initialized at {self.artifacts_dir.resolve()}")
    
    def store_prepared(
        self,
        dataset: PreparedDataset,
        persist_to_disk: bool = True
    ) -> str:
        """Store a prepared dataset and return dataset_id.
        
        Args:
            dataset: PreparedDataset to store
            persist_to_disk: If True, also save to disk as parquet
            
        Returns:
            dataset_id (UUID string)
        """
        dataset_id = str(uuid.uuid4())
        
        # Store in memory
        self._datasets[dataset_id] = dataset
        
        # Optionally persist to disk
        if persist_to_disk:
            try:
                # Save dataframe as parquet
                parquet_path = self.artifacts_dir / f"{dataset_id}.parquet"
                dataset.df.to_parquet(parquet_path, index=False)
                
                # Save metadata as JSON
                meta_path = self.artifacts_dir / f"{dataset_id}_meta.json"
                meta_with_id = {
                    **dataset.meta,
                    "dataset_id": dataset_id,
                    "dataset_hash": dataset.dataset_hash,
                    "stored_at": datetime.utcnow().isoformat()
                }
                with open(meta_path, "w") as f:
                    json.dump(meta_with_id, f, indent=2, default=str)
                
                logger.info(f"Persisted dataset {dataset_id} to disk")
            except Exception as e:
                logger.error(f"Failed to persist dataset to disk: {e}")
        
        logger.info(f"Stored dataset {dataset_id} ({len(dataset.df)} rows, {len(dataset.meta.get('channels', []))} channels)")
        return dataset_id
    
    def get_prepared(self, dataset_id: str) -> PreparedDataset:
        """Retrieve a prepared dataset by ID.
        
        Args:
            dataset_id: UUID string
            
        Returns:
            PreparedDataset
            
        Raises:
            DataNotFound: If dataset_id not found
        """
        # Try memory first
        if dataset_id in self._datasets:
            logger.debug(f"Retrieved dataset {dataset_id} from memory")
            return self._datasets[dataset_id]
        
        # Try loading from disk
        parquet_path = self.artifacts_dir / f"{dataset_id}.parquet"
        meta_path = self.artifacts_dir / f"{dataset_id}_meta.json"
        
        if parquet_path.exists() and meta_path.exists():
            try:
                df = pd.read_parquet(parquet_path)
                with open(meta_path, "r") as f:
                    meta = json.load(f)
                
                dataset_hash = meta.get("dataset_hash", "unknown")
                dataset = PreparedDataset(df=df, meta=meta, dataset_hash=dataset_hash)
                
                # Cache in memory
                self._datasets[dataset_id] = dataset
                
                logger.info(f"Loaded dataset {dataset_id} from disk")
                return dataset
            except Exception as e:
                logger.error(f"Failed to load dataset from disk: {e}")
                raise DataNotFound(f"Dataset {dataset_id} corrupted on disk: {e}")
        
        raise DataNotFound(f"Dataset {dataset_id} not found in memory or disk")
    
    def list_datasets(self) -> Dict[str, Dict]:
        """List all datasets with summary info."""
        summaries = {}
        for dataset_id, dataset in self._datasets.items():
            summaries[dataset_id] = {
                "rows": len(dataset.df),
                "channels": dataset.meta.get("channels", []),
                "date_range": dataset.meta.get("date_range", {}),
                "has_geo": dataset.meta.get("has_geo", False)
            }
        return summaries
    
    def delete_dataset(self, dataset_id: str) -> None:
        """Delete a dataset from memory and disk."""
        # Remove from memory
        if dataset_id in self._datasets:
            del self._datasets[dataset_id]
        
        # Remove from disk
        parquet_path = self.artifacts_dir / f"{dataset_id}.parquet"
        meta_path = self.artifacts_dir / f"{dataset_id}_meta.json"
        
        if parquet_path.exists():
            parquet_path.unlink()
        if meta_path.exists():
            meta_path.unlink()
        
        logger.info(f"Deleted dataset {dataset_id}")


# Global instance
dataset_store = DatasetStore()
