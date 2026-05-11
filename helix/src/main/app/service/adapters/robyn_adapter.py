"""Robyn MMM adapter with optional dependency."""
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

logger = get_logger("robyn_adapter")

# Try to import Robyn
try:
    # import robyn
    # ROBYN_AVAILABLE = True
    # For now, simulate unavailability since it's optional
    ROBYN_AVAILABLE = False
    logger.info("Robyn library not installed - using mock mode")
except ImportError:
    ROBYN_AVAILABLE = False
    logger.warning("Robyn library not available")


class RobynAdapter(ForecastAdapter):
    """Robyn MMM adapter."""
    
    def __init__(self):
        self._baseline = BaselineAdapter()
        self._artifact_store = get_artifact_store()
    
    @property
    def model_id(self) -> str:
        return "robyn"
    
    @property
    def model_version(self) -> str:
        return "1.0.0-mock" if not ROBYN_AVAILABLE else "1.0.0"
    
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
        """Fit Robyn model (or mock)."""
        logger.info(f"Fitting Robyn model for {series_id}")
        
        if not ROBYN_AVAILABLE:
            # Mock fit: just store parameters
            model_obj = {
                "type": "mock_robyn",
                "series_id": series_id,
                "frequency": frequency,
                "spend_multiplier": kwargs.get("spend_multiplier", 1.1),
                "decay": kwargs.get("decay", 0.02),
                "fitted_at": datetime.utcnow().isoformat(),
            }
        else:
            # Real Robyn fit would go here
            # model = robyn.Robyn()
            # model.fit(...)
            # model_obj = model
            raise NotImplementedError("Real Robyn fit not implemented yet")
        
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
        
        logger.info(f"Saved Robyn artifact: {artifact_id}")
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
        """Generate Robyn forecast."""
        logger.info(f"Running Robyn forecast for {series_id}, horizon={horizon}")
        
        params = params or {}
        
        # Load artifact if specified
        model_obj = None
        if artifact_id:
            try:
                model_obj, meta = self._artifact_store.load_artifact(self.model_id, artifact_id)
                logger.info(f"Loaded Robyn artifact: {artifact_id}")
            except Exception as e:
                logger.warning(f"Failed to load artifact {artifact_id}: {e}")
        else:
            # Try to load latest artifact
            latest_id = self._artifact_store.latest_artifact(self.model_id, series_id, frequency)
            if latest_id:
                try:
                    model_obj, meta = self._artifact_store.load_artifact(self.model_id, latest_id)
                    artifact_id = latest_id
                    logger.info(f"Loaded latest Robyn artifact: {artifact_id}")
                except Exception as e:
                    logger.warning(f"Failed to load latest artifact: {e}")
        
        if not ROBYN_AVAILABLE:
            # Mock mode: use baseline + decay factors
            return self._mock_predict(
                df, series_id, horizon, frequency, data_hash, run_id,
                artifact_id, model_obj, params
            )
        else:
            # Real Robyn prediction
            raise OptionalDependencyMissing(
                "robyn",
                "pip install robyn"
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
        """Mock Robyn prediction using baseline + decay."""
        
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
        
        # Get decay factors from artifact or params
        if model_obj:
            spend_multiplier = model_obj.get("spend_multiplier", 1.1)
            decay = model_obj.get("decay", 0.02)
        else:
            spend_multiplier = params.get("spend_multiplier", 1.1)
            decay = params.get("decay", 0.02)
        
        # Apply Robyn-style transformations (adstock decay)
        transformed_points: List[ForecastPointV1] = []
        for idx, point in enumerate(baseline_result.points, start=1):
            # Apply decay factor
            decay_factor = (1 - decay) ** idx
            yhat = point.yhat * spend_multiplier * decay_factor
            
            transformed_points.append(
                ForecastPointV1(
                    ds=point.ds,
                    yhat=yhat,
                    yhat_lower=point.yhat_lower * decay_factor if point.yhat_lower else None,
                    yhat_upper=point.yhat_upper * decay_factor if point.yhat_upper else None,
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
                "spend_multiplier": spend_multiplier,
                "decay": decay,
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
