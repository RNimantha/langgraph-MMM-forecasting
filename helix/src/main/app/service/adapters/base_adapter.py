"""Base adapter interface for forecast models."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import pandas as pd

from src.main.app.graphs_orchestration.tools.contracts_v1 import ForecastResultV1


class ForecastAdapter(ABC):
    """Base interface for forecast adapters."""
    
    @property
    @abstractmethod
    def model_id(self) -> str:
        """Model identifier (e.g., 'baseline', 'meridian', 'robyn')."""
        pass
    
    @property
    @abstractmethod
    def model_version(self) -> str:
        """Model version string."""
        pass
    
    @property
    @abstractmethod
    def supports_fit(self) -> bool:
        """Whether this adapter supports training/fitting."""
        pass
    
    @abstractmethod
    def fit(
        self,
        df: pd.DataFrame,
        series_id: str,
        frequency: str,
        **kwargs
    ) -> str:
        """Fit/train the model and save artifact.
        
        Args:
            df: Training data with 'ds' and 'y' columns
            series_id: Series identifier
            frequency: Frequency (D/W/M)
            **kwargs: Model-specific parameters
            
        Returns:
            artifact_id
            
        Raises:
            NotImplementedError: If supports_fit is False
        """
        pass
    
    @abstractmethod
    def predict(
        self,
        df: pd.DataFrame,
        series_id: str,
        horizon: int,
        frequency: str,
        data_hash: str,
        run_id: str,
        artifact_id: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> ForecastResultV1:
        """Generate forecast.
        
        Args:
            df: Historical data with 'ds' and 'y' columns
            series_id: Series identifier
            horizon: Number of periods to forecast
            frequency: Frequency (D/W/M)
            data_hash: Hash of input data
            run_id: Unique run identifier
            artifact_id: Optional artifact ID to load
            params: Optional model parameters
            
        Returns:
            ForecastResultV1 with provenance and cache info
        """
        pass
