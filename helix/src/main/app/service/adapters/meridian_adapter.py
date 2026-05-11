"""Meridian MMM adapter with optional dependency."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from src.main.app.service.adapters.base_adapter import ForecastAdapter
from src.main.app.service.adapters.baseline_adapter import BaselineAdapter
from src.main.app.service.artifact_store import get_artifact_store
from src.main.app.graphs_orchestration.tools.contracts_v1 import (
    CacheInfoV1,
    ForecastPointV1,
    ForecastResultV1,
    ProvenanceV1,
)
from src.main.app.utils.errors import OptionalDependencyMissing, ValidationError
from src.main.app.utils.utils import get_logger

logger = get_logger("meridian_adapter")

# Try to import Meridian (lightweight-mmm)
try:
    # import lightweight_mmm as meridian
    # MERIDIAN_AVAILABLE = True
    # For now, simulate unavailability since it's optional
    MERIDIAN_AVAILABLE = False
    logger.info("Meridian library not installed - using mock mode")
except ImportError:
    MERIDIAN_AVAILABLE = False
    logger.warning("Meridian library not available")


class MeridianAdapter(ForecastAdapter):
    """Meridian MMM adapter."""
    
    def __init__(self):
        self._baseline = BaselineAdapter()
        self._artifact_store = get_artifact_store()
    
    @property
    def model_id(self) -> str:
        return "meridian"
    
    @property
    def model_version(self) -> str:
        return "1.0.0-mock" if not MERIDIAN_AVAILABLE else "1.0.0"
    
    @property
    def supports_fit(self) -> bool:
        return True
    
    def fit(
        self,
        df: pd.DataFrame,
        series_id: str,
        frequency: str,
        **kwargs
    ) -> str:
        """Fit Meridian model (or mock)."""
        logger.info(f"Fitting Meridian model for {series_id}")
        
        if not MERIDIAN_AVAILABLE:
            # Mock fit: just store parameters
            model_obj = {
                "type": "mock_meridian",
                "series_id": series_id,
                "frequency": frequency,
                "trend_factor": kwargs.get("trend_factor", 1.05),
                "channel_uplift": kwargs.get("channel_uplift", 0.02),
                "fitted_at": datetime.utcnow().isoformat(),
            }
        else:
            # Real Meridian fit would go here
            # model = meridian.LightweightMMM()
            # model.fit(...)
            # model_obj = model
            raise NotImplementedError("Real Meridian fit not implemented yet")
        
        # Save artifact
        meta = {
            "series_id": series_id,
            "frequency": frequency,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "created_at": datetime.utcnow().isoformat(),
            "params": kwargs,
        }
        
        artifact_id = self._artifact_store.save_artifact(
            model_id=self.model_id,
            model_obj=model_obj,
            meta=meta,
        )
        
        logger.info(f"Saved Meridian artifact: {artifact_id}")
        return artifact_id
    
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
        """Generate Meridian forecast."""
        logger.info(f"Running Meridian forecast for {series_id}, horizon={horizon}")
        
        params = params or {}
        
        # Load artifact if specified
        model_obj = None
        if artifact_id:
            try:
                model_obj, meta = self._artifact_store.load_artifact(self.model_id, artifact_id)
                logger.info(f"Loaded Meridian artifact: {artifact_id}")
            except Exception as e:
                logger.warning(f"Failed to load artifact {artifact_id}: {e}")
        else:
            # Try to load latest artifact
            latest_id = self._artifact_store.latest_artifact(self.model_id, series_id, frequency)
            if latest_id:
                try:
                    model_obj, meta = self._artifact_store.load_artifact(self.model_id, latest_id)
                    artifact_id = latest_id
                    logger.info(f"Loaded latest Meridian artifact: {artifact_id}")
                except Exception as e:
                    logger.warning(f"Failed to load latest artifact: {e}")
        
        if not MERIDIAN_AVAILABLE:
            # Mock mode: use baseline + uplift factors
            return self._mock_predict(
                df, series_id, horizon, frequency, data_hash, run_id,
                artifact_id, model_obj, params
            )
        else:
            # Real Meridian prediction
            raise OptionalDependencyMissing(
                "lightweight-mmm",
                "pip install lightweight-mmm"
            )
    
    def _mock_predict(
        self,
        df: pd.DataFrame,
        series_id: str,
        horizon: int,
        frequency: str,
        data_hash: str,
        run_id: str,
        artifact_id: Optional[str],
        model_obj: Optional[Dict],
        params: Dict[str, Any],
    ) -> ForecastResultV1:
        """Mock Meridian prediction using baseline + uplift."""
        
        # Get baseline forecast
        baseline_result = self._baseline.predict(
            df=df,
            series_id=series_id,
            horizon=horizon,
            frequency=frequency,
            data_hash=data_hash,
            run_id=run_id,
            params=params,
        )
        
        # Get uplift factors from artifact or params
        if model_obj:
            trend_factor = model_obj.get("trend_factor", 1.05)
            channel_uplift = model_obj.get("channel_uplift", 0.02)
        else:
            trend_factor = params.get("trend_factor", 1.05)
            channel_uplift = params.get("channel_uplift", 0.02)
        
        # Apply Meridian-style transformations
        transformed_points: List[ForecastPointV1] = []
        for idx, point in enumerate(baseline_result.points, start=1):
            # Apply growth trend
            growth = trend_factor ** (idx / max(1, horizon))
            yhat = point.yhat * growth * (1 + channel_uplift)
            
            transformed_points.append(
                ForecastPointV1(
                    ds=point.ds,
                    yhat=yhat,
                    yhat_lower=point.yhat_lower * (1 + channel_uplift) if point.yhat_lower else None,
                    yhat_upper=point.yhat_upper * (1 + channel_uplift) if point.yhat_upper else None,
                )
            )
        
        # Create table
        table = [
            {
                "date": p.ds.strftime("%Y-%m-%d"),
                "yhat": round(p.yhat, 2),
                "yhat_lower": round(p.yhat_lower, 2) if p.yhat_lower is not None else None,
                "yhat_upper": round(p.yhat_upper, 2) if p.yhat_upper is not None else None,
            }
            for p in transformed_points
        ]
        
        # Create provenance
        provenance = ProvenanceV1(
            run_id=run_id,
            created_at=datetime.utcnow(),
            data_hash=data_hash,
            model_version=self.model_version,
            artifact_id=artifact_id,
            params_used={
                "trend_factor": trend_factor,
                "channel_uplift": channel_uplift,
                "base_model": "baseline",
                "mode": "mock",
            }
        )
        
        # Cache info (will be updated by cache service)
        cache_info = CacheInfoV1(
            cache_hit=False,
            cache_layer="none",
            cache_key="",
        )
        
        return ForecastResultV1(
            points=transformed_points,
            table=table,
            provenance=provenance,
            cache=cache_info,
        )
