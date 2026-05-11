"""Pydantic schemas for MMM API endpoints."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# Load Data Endpoint Schemas
class ChannelMapping(BaseModel):
    """Mapping for a single channel."""
    spend: str = Field(..., description="Column name for spend data (required)")
    impressions: Optional[str] = Field(None, description="Column name for impressions (optional, can be null)")
    clicks: Optional[str] = Field(None, description="Column name for clicks (optional, can be null)")


class StrictnessOptions(BaseModel):
    """Options controlling validation strictness."""
    strict_channels: bool = Field(True, description="Error if mapped channel spend column is missing")
    strict_optional: bool = Field(False, description="Error if mapped impressions/clicks are missing")
    strict_controls: bool = Field(False, description="Error if mapped control variables are missing")


class DataMapping(BaseModel):
    """Column mapping configuration for CSV data."""
    date: str = Field(..., description="Column name for date (required)")
    kpi: str = Field(..., description="Column name for KPI/target variable (required)")
    geo: Optional[str] = Field(None, description="Column name for geo/region (optional, can be null)")
    channels: Dict[str, ChannelMapping] = Field(..., description="Channel mappings (at least one required)")
    controls: Optional[List[str]] = Field(default_factory=list, description="Control variable column names (optional)")
    options: Optional[StrictnessOptions] = Field(None, description="Validation strictness options (optional)")


class LoadDataRequest(BaseModel):
    """Request to load and prepare MMM data."""
    csv_path: str = Field(..., description="Path to CSV file on server")
    mapping: DataMapping = Field(..., description="Column mapping configuration")
    delimiter: str = Field(",", description="CSV delimiter")
    encoding: str = Field("utf-8", description="File encoding")
    persist_to_disk: bool = Field(True, description="Whether to save prepared data to disk")


class LoadDataResponse(BaseModel):
    """Response from load-data endpoint."""
    dataset_id: str = Field(..., description="Unique dataset identifier")
    status: Literal["success", "failed"] = Field(..., description="Load status")
    message: str = Field(..., description="Status message")
    schema_summary: Dict[str, Any] = Field(..., description="Dataset schema and statistics")


# Run MMM Endpoint Schemas
class MeridianConfigSchema(BaseModel):
    """Configuration for Meridian model run."""
    roi_calibration: Optional[Dict[str, float]] = Field(None, description="ROI calibration values by channel")
    prior_distribution: str = Field("normal", description="Prior distribution type")
    max_iter: int = Field(1000, ge=100, le=10000, description="Maximum iterations")
    seed: int = Field(42, description="Random seed for reproducibility")
    extra_params: Optional[Dict[str, Any]] = Field(None, description="Additional model parameters")


class RunMMMRequest(BaseModel):
    """Request to run MMM model."""
    dataset_id: str = Field(..., description="Dataset identifier from load-data")
    config: Optional[MeridianConfigSchema] = Field(None, description="Model configuration")
    use_cache: bool = Field(True, description="Whether to use cached results if available")


class RunMMMResponse(BaseModel):
    """Response from run endpoint."""
    job_id: str = Field(..., description="Unique job identifier")
    status: Literal["queued", "running", "succeeded", "failed"] = Field(..., description="Job status")
    message: str = Field(..., description="Status message")
    estimated_time_seconds: Optional[int] = Field(None, description="Estimated completion time")


# Job Status Endpoint Schema
class JobStatusResponse(BaseModel):
    """Response from status endpoint."""
    job_id: str = Field(..., description="Job identifier")
    status: Literal["queued", "running", "succeeded", "failed"] = Field(..., description="Job status")
    message: str = Field(..., description="Status message")
    progress_percent: Optional[int] = Field(None, ge=0, le=100, description="Progress percentage")
    created_at: str = Field(..., description="Job creation timestamp")
    completed_at: Optional[str] = Field(None, description="Job completion timestamp")


# Results Endpoint Schemas
class ContributionRow(BaseModel):
    """Single row in contribution table."""
    channel: str = Field(..., description="Channel name")
    contribution: float = Field(..., description="Total contribution to KPI")
    roi: float = Field(..., description="Return on investment")
    mroi: Optional[float] = Field(None, description="Marginal return on investment")


class TimeseriesData(BaseModel):
    """Timeseries decomposition data."""
    date: List[str] = Field(..., description="Dates")
    baseline: List[float] = Field(..., description="Baseline values")
    incremental_by_channel: Dict[str, List[float]] = Field(..., description="Incremental contributions by channel")


class MMMResultData(BaseModel):
    """Core MMM result data."""
    contribution_table: List[ContributionRow] = Field(..., description="Channel contribution table")
    timeseries: TimeseriesData = Field(..., description="Timeseries decomposition")
    fit_metrics: Dict[str, float] = Field(..., description="Model fit metrics (R², MAPE, etc.)")
    model_params: Dict[str, Any] = Field(..., description="Model parameters used")


class VizSpec(BaseModel):
    """Plotly visualization specification."""
    plotly_spec: Dict[str, Any] = Field(..., description="Plotly JSON specification")


# Suggest Mapping Endpoint Schemas
class SuggestMappingRequest(BaseModel):
    """Request to auto-suggest column mapping."""
    csv_path: str = Field(..., description="Path to CSV file on server")
    delimiter: str = Field(",", description="CSV delimiter")
    encoding: str = Field("utf-8", description="File encoding")


class SuggestMappingResponse(BaseModel):
    """Response from suggest-mapping endpoint."""
    suggested_mapping: Dict[str, Any] = Field(..., description="Auto-detected column mapping")
    confidence: Dict[str, float] = Field(..., description="Confidence scores for each detection")
    message: str = Field(..., description="Status message")


class ResultResponse(BaseModel):
    """Response from results endpoint - matches Helix format."""
    summary: str = Field(..., description="Plain-English summary of results")
    mmm: MMMResultData = Field(..., description="MMM results")
    viz: VizSpec = Field(..., description="Visualization specification")
    metadata: Dict[str, Any] = Field(..., description="Job and model metadata")


# Error Response Schema
class ErrorResponse(BaseModel):
    """Error response."""
    status: Literal["error"] = Field("error", description="Status")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
