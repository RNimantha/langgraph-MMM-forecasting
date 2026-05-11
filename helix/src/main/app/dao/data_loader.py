"""Data loader - centralized data access."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd


class DataLoader:
    """Data access layer for loading time series and datasets."""
    
    def __init__(self, data_dir: Optional[Path] = None):
        """Initialize data loader.
        
        Args:
            data_dir: Path to data directory
        """
        if data_dir is None:
            data_dir = Path(__file__).parent / "data"
        
        self.data_dir = Path(data_dir)
    
    def load_series(self, series_id: str) -> pd.DataFrame:
        """Load time series data.
        
        Args:
            series_id: Series identifier
            
        Returns:
            DataFrame with 'ds' and 'y' columns
        """
        # Delegate to existing demo_data module
        from src.main.app.dao.data.demo_data import load_series as _load_series
        return _load_series(series_id)
    
    def load_csv(self, file_path: str, **kwargs) -> pd.DataFrame:
        """Load CSV file.
        
        Args:
            file_path: Path to CSV file
            **kwargs: Additional pandas read_csv arguments
            
        Returns:
            DataFrame
        """
        return pd.read_csv(file_path, **kwargs)
