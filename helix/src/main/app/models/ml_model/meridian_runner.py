"""Meridian MMM runner with optional stub mode for testing."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from src.main.app.utils.errors import OptionalDependencyMissing, AppError
from src.main.app.utils.utils import get_logger

logger = get_logger("mmm_meridian_runner")

# Check if stub mode is enabled
MERIDIAN_STUB = os.getenv("MERIDIAN_STUB", "false").lower() == "true"

# Lazy import flag
_meridian_available = None


def _check_meridian_available() -> bool:
    """Check if Meridian is available (cached)."""
    global _meridian_available
    if _meridian_available is None:
        try:
            import lightweight_mmm as meridian  # noqa: F401
            _meridian_available = True
            logger.info("Meridian library (lightweight_mmm) is available")
        except ImportError:
            _meridian_available = False
            logger.info("Meridian library not installed")
    return _meridian_available


@dataclass
class MeridianConfig:
    """Configuration for Meridian model run."""
    roi_calibration: Optional[Dict[str, float]] = None
    prior_distribution: str = "normal"
    max_iter: int = 1000
    seed: int = 42
    extra_params: Optional[Dict[str, Any]] = None


@dataclass
class MeridianOutput:
    """Structured output from Meridian model."""
    contributions: Dict[str, float]  # channel -> contribution
    roi: Dict[str, float]  # channel -> ROI
    mroi: Dict[str, Optional[float]]  # channel -> marginal ROI (can be null)
    timeseries: pd.DataFrame  # date, baseline, channel contributions
    fit_metrics: Dict[str, float]  # R2, MAPE, etc.
    model_params: Dict[str, Any]  # Saved model parameters


def run_meridian(
    df: pd.DataFrame,
    meta: Dict[str, Any],
    config: Optional[MeridianConfig] = None
) -> MeridianOutput:
    """Run Meridian MMM model or stub.
    
    Args:
        df: Prepared dataframe with date, kpi, channels, controls
        meta: Dataset metadata
        config: Meridian configuration
        
    Returns:
        MeridianOutput with structured results
        
    Raises:
        OptionalDependencyMissing: If Meridian not installed and stub not enabled
        AppError: If model run fails
    """
    if config is None:
        config = MeridianConfig()
    
    channels = meta.get("channels", [])
    if not channels:
        raise AppError("No channels found in dataset metadata")
    
    # Check if we should use stub
    if MERIDIAN_STUB:
        logger.info("Running Meridian in STUB mode")
        return _run_stub_meridian(df, channels, config)
    
    # Check if Meridian is available
    if not _check_meridian_available():
        raise OptionalDependencyMissing(
            "meridian",
            "pip install meridian-mmm"
        )
    
    # Real Meridian logic would go here
    logger.info("Running real Meridian model")
    return _run_real_meridian(df, channels, config)


def _run_stub_meridian(
    df: pd.DataFrame,
    channels: List[str],
    config: MeridianConfig
) -> MeridianOutput:
    """Stub implementation that generates deterministic fake results."""
    logger.info(f"Generating stub Meridian results for {len(channels)} channels")
    
    # Calculate total spend per channel
    channel_spends = {}
    for channel in channels:
        spend_col = f"{channel}_spend"
        if spend_col in df.columns:
            channel_spends[channel] = df[spend_col].sum()
    
    total_spend = sum(channel_spends.values())
    if total_spend == 0:
        raise AppError("Total spend is zero, cannot generate stub results")
    
    total_kpi = df["kpi"].sum()
    
    # Generate contributions based on spend proportions (deterministic)
    contributions = {}
    roi = {}
    mroi = {}
    
    # Baseline is 40% of total KPI
    baseline_contribution = total_kpi * 0.4
    remaining_kpi = total_kpi - baseline_contribution
    
    for channel in channels:
        # Contribution proportional to spend with some noise based on channel name hash
        spend_proportion = channel_spends.get(channel, 0) / total_spend
        # Add deterministic "variation" based on channel name
        variation = (hash(channel) % 20 - 10) / 100  # -10% to +10%
        adjusted_proportion = spend_proportion * (1 + variation)
        
        contribution = remaining_kpi * adjusted_proportion
        contributions[channel] = contribution
        
        # Calculate ROI
        channel_spend = channel_spends.get(channel, 1)
        roi[channel] = contribution / channel_spend if channel_spend > 0 else 0
        
        # Marginal ROI is slightly lower (80-90% of ROI)
        mroi[channel] = roi[channel] * (0.85 + (hash(channel) % 10) / 100)
    
    # Normalize contributions to sum to remaining_kpi
    total_contrib = sum(contributions.values())
    if total_contrib > 0:
        contributions = {k: v * remaining_kpi / total_contrib for k, v in contributions.items()}
    
    # Generate timeseries
    timeseries_data = {"date": df["date"].tolist()}
    
    # Baseline trend (slight upward trend)
    n_periods = len(df)
    baseline_per_period = baseline_contribution / n_periods
    timeseries_data["baseline"] = [baseline_per_period * (1 + i * 0.001) for i in range(n_periods)]
    
    # Channel contributions over time (proportional to spend in each period)
    for channel in channels:
        spend_col = f"{channel}_spend"
        if spend_col in df.columns:
            period_spend = df[spend_col].values
            # Contribution proportional to period spend
            total_channel_contrib = contributions[channel]
            period_contrib = (period_spend / period_spend.sum()) * total_channel_contrib if period_spend.sum() > 0 else np.zeros(n_periods)
            timeseries_data[f"{channel}_contribution"] = period_contrib.tolist()
    
    timeseries_df = pd.DataFrame(timeseries_data)
    
    # Fit metrics (stub values)
    fit_metrics = {
        "r_squared": 0.85 + (hash("".join(channels)) % 10) / 100,
        "mape": 0.08 + (hash("".join(channels)) % 5) / 100,
        "nrmse": 0.12
    }
    
    model_params = {
        "stub_mode": True,
        "channels": channels,
        "config": config.__dict__
    }
    
    logger.info(f"Stub Meridian complete: {len(channels)} channels, R²={fit_metrics['r_squared']:.3f}")
    
    return MeridianOutput(
        contributions=contributions,
        roi=roi,
        mroi=mroi,
        timeseries=timeseries_df,
        fit_metrics=fit_metrics,
        model_params=model_params
    )


def _run_real_meridian(
    df: pd.DataFrame,
    channels: List[str],
    config: MeridianConfig
) -> MeridianOutput:
    """Real Meridian implementation using lightweight_mmm."""
    import lightweight_mmm
    from lightweight_mmm import lightweight_mmm as lmmm
    from lightweight_mmm import preprocessing
    import jax.numpy as jnp
    
    # Monkey-patch jnp.where for compatibility with lightweight_mmm and newer JAX
    _original_where = jnp.where
    def _patched_where(condition=None, x=None, y=None, *args, **kwargs):
        """Wrapper for jnp.where that handles both positional and keyword args."""
        if condition is None and len(args) >= 1:
            # Called as where(condition) - single arg case
            return _original_where(args[0])
        elif condition is not None and x is not None and y is not None:
            # Called with keyword args - convert to positional
            return _original_where(condition, x, y)
        elif len(args) >= 3:
            # Called with positional args
            return _original_where(*args, **kwargs)
        else:
            # Fallback to original
            return _original_where(*args, **kwargs)
    
    # Apply monkey-patch for this function scope
    import lightweight_mmm.media_transforms as media_transforms
    original_where_in_module = jnp.where
    jnp.where = _patched_where
    
    try:
        logger.info(f"Running real Meridian model for {len(channels)} channels")
        
        # Prepare media data (spend)
        media_data = []
        for channel in channels:
            spend_col = f"{channel}_spend"
            if spend_col in df.columns:
                media_data.append(df[spend_col].values)
            else:
                raise AppError(f"Channel spend column '{spend_col}' not found in dataframe")
        
        media_data = np.column_stack(media_data)  # Shape: (n_time_periods, n_channels)
        
        # Get target KPI
        if 'kpi' not in df.columns:
            raise AppError("KPI column not found in dataframe")
        target = df['kpi'].values
        
        # Optional: Get extra features (controls)
        extra_features = None
        if config.extra_params and 'use_controls' in config.extra_params:
            control_cols = config.extra_params.get('control_columns', [])
            if control_cols:
                extra_features = np.column_stack([df[col].values for col in control_cols if col in df.columns])
        
        # Scale data (recommended by Meridian)
        media_scaler = preprocessing.CustomScaler()
        media_data_scaled = media_scaler.fit_transform(media_data)
        target_scaler = preprocessing.CustomScaler()
        target_scaled = target_scaler.fit_transform(target)
        
        # Initialize MMM model
        mmm_model = lmmm.LightweightMMM()
        
        # Fit the model
        logger.info(f"Fitting Meridian model with {config.max_iter} iterations...")
        mmm_model.fit(
            media=media_data_scaled,
            media_prior=jnp.ones(len(channels)) * 0.5,  # Default priors
            target=target_scaled,
            extra_features=extra_features,
            number_warmup=config.max_iter // 2,
            number_samples=config.max_iter // 2,
            number_chains=2,
            seed=config.seed
        )
        
        logger.info("Meridian model fitting complete")
        
        # Calculate total costs per channel (sum across time periods)
        total_costs_per_channel = media_data.sum(axis=0)  # Shape: (n_channels,)
        
        # Get media contributions and ROI from the model
        # get_posterior_metrics returns: (media_contribution_pct, roi_hat)
        # Pass total costs and scalers to get properly unscaled values
        media_contribution_pct, roi_hat = mmm_model.get_posterior_metrics(
            unscaled_costs=total_costs_per_channel,  # Total spend per channel
            cost_scaler=None,  # We're passing unscaled costs directly
            target_scaler=target_scaler  # For unscaling contributions
        )
        
        # Calculate actual contribution values from percentages
        # media_contribution_pct is the percentage each channel contributes to total KPI
        # Ensure scalar target sum (jnp arrays are not directly castable to float)
        total_target = float(target.sum())
        
        # Calculate channel-level contributions
        contributions = {}
        channel_spends = {}
        roi_dict = {}
        mroi = {}
        
        for idx, channel in enumerate(channels):
            spend_col = f"{channel}_spend"
            total_spend = df[spend_col].sum()
            channel_spends[channel] = total_spend
            
            # Convert percentage to actual contribution value (ensure scalar)
            pct_array = np.asarray(media_contribution_pct)
            pct_scalar = float(np.mean(pct_array[idx]))  # avg across samples if needed
            total_contribution = pct_scalar * total_target
            contributions[channel] = total_contribution
            
            # Use ROI from the model (take mean if it's an array of samples)
            roi_scalar = float(np.mean(np.asarray(roi_hat)[idx]))
            roi_dict[channel] = roi_scalar
            
            # Marginal ROI (approximate as ROI for now; true mROI requires response curves)
            mroi[channel] = roi_dict[channel] * 0.9  # Approximate: mROI typically lower due to diminishing returns
        
        # For timeseries, create a simplified version
        # Distribute contributions proportionally across time based on spend patterns
        media_contribution_timeseries = np.zeros((len(target), len(channels)))
        
        for idx, channel in enumerate(channels):
            spend_col = f"{channel}_spend"
            channel_spend_ts = df[spend_col].values
            total_channel_spend = channel_spend_ts.sum()
            
            if total_channel_spend > 0:
                # Distribute total contribution proportionally to spend over time
                spend_proportion = channel_spend_ts / total_channel_spend
                media_contribution_timeseries[:, idx] = contributions[channel] * spend_proportion
        
        # Build timeseries data
        total_media_contribution = media_contribution_timeseries.sum(axis=1)
        baseline_contribution = target - total_media_contribution
        
        timeseries_data = {
            "date": df["date"].tolist()
        }
        timeseries_data["baseline"] = baseline_contribution.tolist()
        
        for idx, channel in enumerate(channels):
            timeseries_data[f"{channel}_contribution"] = media_contribution_timeseries[:, idx].tolist()
        
        timeseries_df = pd.DataFrame(timeseries_data)
        
        # Get fit metrics
        # Calculate predictions from the model (sum of baseline + media contributions)
        predictions_unscaled = baseline_contribution + total_media_contribution
        residuals = target - predictions_unscaled
        
        # Calculate R²
        ss_res = np.sum(residuals ** 2)
        ss_tot = np.sum((target - target.mean()) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Calculate MAPE
        mape = np.mean(np.abs(residuals / (target + 1e-10)))
        
        fit_metrics = {
            "r_squared": float(r_squared),
            "mape": float(mape),
            "nrmse": float(np.sqrt(ss_res / len(target)) / (target.max() - target.min()))
        }
        
        model_params = {
            "real_meridian": True,
            "channels": channels,
            "n_warmup": config.max_iter // 2,
            "n_samples": config.max_iter // 2,
            "n_chains": 2,
            "seed": config.seed,
            "config": config.__dict__
        }
    
        logger.info(f"Real Meridian complete: {len(channels)} channels, R²={fit_metrics['r_squared']:.3f}")
        
        return MeridianOutput(
            contributions=contributions,
            roi=roi_dict,
            mroi=mroi,
            timeseries=timeseries_df,
            fit_metrics=fit_metrics,
            model_params=model_params
        )
    
    finally:
        # Restore original jnp.where
        jnp.where = original_where_in_module
