"""Baseline seasonal naive forecast adapter."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from src.main.app.service.adapters.base_adapter import ForecastAdapter
from src.main.app.graphs_orchestration.tools.contracts_v1 import (
    CacheInfoV1,
    ForecastPointV1,
    ForecastResultV1,
    ProvenanceV1,
)
from src.main.app.utils.errors import ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("baseline_adapter")


class BaselineAdapter(ForecastAdapter):
    """Baseline seasonal naive forecast adapter."""
    
    @property
    def model_id(self) -> str:
        return "baseline"
    
    @property
    def model_version(self) -> str:
        return "1.0.0"
    
    @property
    def supports_fit(self) -> bool:
        return False  # No training needed for seasonal naive
    
    def fit(
        self,
        df: pd.DataFrame,
        series_id: str,
        frequency: str,
        **kwargs
    ) -> str:
        raise NotImplementedError("Baseline adapter does not support fitting")
    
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
        """Generate baseline seasonal naive forecast."""
        logger.info(f"Running baseline forecast for {series_id}, horizon={horizon}")
        
        if df.empty:
            raise ValidationError("Empty dataframe provided")
        
        # Ensure df has 'ds' and 'y' columns
        if 'ds' not in df.columns or 'y' not in df.columns:
            raise ValidationError("DataFrame must have 'ds' and 'y' columns")
        
        # Sort by date
        df = df.sort_values('ds').reset_index(drop=True)
        
        # Determine seasonal period
        freq_upper = frequency.upper()
        seasonal_period = 7 if freq_upper == "D" else 4
        
        # Get last N values as pattern
        pattern = df['y'].tail(seasonal_period).tolist()
        
        if len(pattern) == 0:
            raise ValidationError("Insufficient historical data")
        
        # Calculate spread for confidence intervals
        rolling_std = df['y'].rolling(window=seasonal_period, min_periods=1).std().iloc[-1]
        spread = rolling_std if pd.notna(rolling_std) else df['y'].std()
        spread = float(spread if pd.notna(spread) else 1.0)
        
        # Generate forecast points
        last_date = df['ds'].iloc[-1]
        freq_offset = pd.tseries.frequencies.to_offset(freq_upper)
        
        points: List[ForecastPointV1] = []
        for i in range(1, horizon + 1):
            pattern_idx = (i - 1) % len(pattern)
            yhat = float(pattern[pattern_idx])
            next_date = last_date + freq_offset * i
            
            lower = yhat - 1.28 * spread
            upper = yhat + 1.28 * spread
            
            points.append(
                ForecastPointV1(
                    ds=next_date.to_pydatetime() if hasattr(next_date, 'to_pydatetime') else next_date,
                    yhat=yhat,
                    yhat_lower=lower,
                    yhat_upper=upper,
                )
            )
        
        # Create table representation
        table = [
            {
                "date": p.ds.strftime("%Y-%m-%d"),
                "yhat": round(p.yhat, 2),
                "yhat_lower": round(p.yhat_lower, 2) if p.yhat_lower is not None else None,
                "yhat_upper": round(p.yhat_upper, 2) if p.yhat_upper is not None else None,
            }
            for p in points
        ]
        
        # Create provenance
        provenance = ProvenanceV1(
            run_id=run_id,
            created_at=datetime.utcnow(),
            data_hash=data_hash,
            model_version=self.model_version,
            artifact_id=None,  # No artifact for baseline
            params_used={
                "seasonal_period": seasonal_period,
                "spread_method": "rolling_std",
                "history_points": len(df),
            }
        )
        
        # Cache info (will be updated by cache service)
        cache_info = CacheInfoV1(
            cache_hit=False,
            cache_layer="none",
            cache_key="",
        )
        
        return ForecastResultV1(
            points=points,
            table=table,
            provenance=provenance,
            cache=cache_info,
        )
