"""FastAPI routes for MMM (Marketing Mix Modeling) endpoints."""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, HTTPException, status

from app.ml_model.data_reader import load_and_prepare, suggest_mapping as suggest_mapping_fn
from app.ml_model.dataset_store import dataset_store
from app.ml_model.meridian_runner import MeridianConfig, run_meridian
from app.ml_model.output_parser import parse_meridian_output
from app.ml_model.viz_builder import build_mmm_viz
from app.schemas.mmm import (
    LoadDataRequest, LoadDataResponse,
    RunMMMRequest, RunMMMResponse,
    JobStatusResponse, ResultResponse,
    MMMResultData, TimeseriesData, ContributionRow, VizSpec,
    SuggestMappingRequest, SuggestMappingResponse
)
from app.service.redis_cache_service import get_redis_cache

redis_cache_service = get_redis_cache()
from app.util.errors import ValidationError, DataNotFound, AppError, OptionalDependencyMissing
from app.util.utils import get_logger

logger = get_logger("mmm_routes")

router = APIRouter(prefix="/mmm", tags=["MMM"])

# Job registry (in-memory for PoC)
_jobs: Dict[str, Dict] = {}

# Result cache (in-memory + Redis L2)
_result_cache: Dict[str, Dict] = {}
CACHE_TTL_SECONDS = 3600  # 1 hour


def _build_cache_key(dataset_id: str, config_dict: Dict) -> str:
    """Build cache key for MMM results."""
    config_json = json.dumps(config_dict, sort_keys=True)
    hash_input = f"{dataset_id}:{config_json}"
    cache_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:16]
    return f"mmm:meridian:{cache_hash}"


def _get_cached_result(cache_key: str) -> Optional[Dict]:
    """Get result from L1 (memory) or L2 (Redis) cache."""
    # Try L1
    if cache_key in _result_cache:
        cached = _result_cache[cache_key]
        if time.time() - cached["cached_at"] < CACHE_TTL_SECONDS:
            logger.debug(f"L1 cache hit for {cache_key}")
            return cached["result"]
        else:
            del _result_cache[cache_key]
    
    # Try L2 (Redis)
    redis_key = f"helix:{cache_key}"
    cached_payload = redis_cache_service.get_json(redis_key)
    if cached_payload:
        logger.debug(f"L2 (Redis) cache hit for {cache_key}")
        # Populate L1
        _result_cache[cache_key] = {
            "result": cached_payload,
            "cached_at": time.time()
        }
        return cached_payload
    
    logger.debug(f"Cache miss for {cache_key}")
    return None


def _set_cached_result(cache_key: str, result: Dict) -> None:
    """Set result in L1 and L2 cache."""
    # Set L1
    _result_cache[cache_key] = {
        "result": result,
        "cached_at": time.time()
    }
    
    # Set L2 (Redis)
    redis_key = f"helix:{cache_key}"
    redis_cache_service.set_json(redis_key, result, ttl_seconds=CACHE_TTL_SECONDS)
    logger.debug(f"Cached result for {cache_key}")


def _generate_summary(mmm_data: MMMResultData) -> str:
    """Generate deterministic summary from MMM results."""
    contrib_table = mmm_data.contribution_table
    
    if not contrib_table:
        return "No channel contributions found in the model results."
    
    # Sort by contribution
    sorted_contrib = sorted(contrib_table, key=lambda x: x.contribution, reverse=True)
    
    # Top channel
    top_channel = sorted_contrib[0]
    total_contrib = sum(c.contribution for c in contrib_table)
    top_pct = (top_channel.contribution / total_contrib * 100) if total_contrib > 0 else 0
    
    # Build summary using only numbers from results
    summary_parts = [
        f"Marketing Mix Model identified {len(contrib_table)} channel(s) contributing to KPI.",
        f"Top channel: {top_channel.channel.replace('_', ' ').title()} with {top_channel.contribution:.2f} contribution ({top_pct:.1f}% of total incremental).",
    ]
    
    # ROI insights
    high_roi_channels = [c for c in contrib_table if c.roi > 2.0]
    if high_roi_channels:
        roi_names = ", ".join([c.channel.replace("_", " ").title() for c in high_roi_channels])
        summary_parts.append(f"High-performing channels (ROI > 2.0): {roi_names}.")
    
    # Fit quality
    fit_metrics = mmm_data.fit_metrics
    r_squared = fit_metrics.get("r_squared", 0)
    summary_parts.append(f"Model fit: R² = {r_squared:.3f}.")
    
    return " ".join(summary_parts)


@router.post("/load-data", response_model=LoadDataResponse, status_code=status.HTTP_201_CREATED)
def load_data(request: LoadDataRequest) -> LoadDataResponse:
    """Load and prepare CSV data for MMM.
    
    Validates data, applies column mapping, and stores prepared dataset.
    """
    start_time = time.perf_counter()
    logger.info(f"Loading data from {request.csv_path}")
    
    try:
        # Convert Pydantic models to dict for data_reader
        mapping_dict = {
            "date": request.mapping.date,
            "kpi": request.mapping.kpi,
            "geo": request.mapping.geo,
            "channels": {
                name: {
                    "spend": ch.spend,
                    "impressions": ch.impressions,
                    "clicks": ch.clicks
                }
                for name, ch in request.mapping.channels.items()
            },
            "controls": request.mapping.controls or []
        }
        
        # Add strictness options if provided
        if request.mapping.options:
            mapping_dict["_options"] = {
                "strict_channels": request.mapping.options.strict_channels,
                "strict_optional": request.mapping.options.strict_optional,
                "strict_controls": request.mapping.options.strict_controls
            }
        
        # Load and prepare data
        prepared = load_and_prepare(
            csv_path=request.csv_path,
            mapping=mapping_dict,
            delimiter=request.delimiter,
            encoding=request.encoding
        )
        
        # Store dataset
        dataset_id = dataset_store.store_prepared(
            prepared,
            persist_to_disk=request.persist_to_disk
        )
        
        # Build expanded schema summary
        schema_summary = {
            "rows": prepared.meta["rows"],
            "columns": prepared.meta["columns"],
            "date_range": prepared.meta["date_range"],
            "channels": prepared.meta["channels"],
            "controls": prepared.meta["controls"],
            "has_geo": prepared.meta["has_geo"],
            "dataset_hash": prepared.dataset_hash,
            "columns_used": prepared.meta["columns_used"],
            "columns_dropped": prepared.meta["columns_dropped"],
            "warnings": prepared.meta["warnings"],
            "inferred_frequency": prepared.meta["inferred_frequency"],
            "strictness": prepared.meta["strictness"]
        }
        
        latency_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Data loaded successfully: {dataset_id} ({latency_ms:.2f}ms)")
        
        return LoadDataResponse(
            dataset_id=dataset_id,
            status="success",
            message=f"Data loaded and prepared successfully ({prepared.meta['rows']} rows, {len(prepared.meta['channels'])} channels)",
            schema_summary=schema_summary
        )
    
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.exception(f"Unexpected error loading data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load data: {e}"
        )


@router.post("/run", response_model=RunMMMResponse, status_code=status.HTTP_202_ACCEPTED)
def run_mmm(request: RunMMMRequest) -> RunMMMResponse:
    """Run Meridian MMM model.
    
    This is synchronous for PoC but returns job_id for consistent API.
    """
    start_time = time.perf_counter()
    job_id = str(uuid.uuid4())
    
    logger.info(f"Starting MMM job {job_id} for dataset {request.dataset_id}")
    
    # Create job record
    _jobs[job_id] = {
        "job_id": job_id,
        "dataset_id": request.dataset_id,
        "status": "running",
        "message": "Model is running",
        "created_at": datetime.utcnow().isoformat(),
        "completed_at": None,
        "progress_percent": 0
    }
    
    try:
        # Get dataset
        prepared = dataset_store.get_prepared(request.dataset_id)
        
        # Build config
        if request.config:
            config = MeridianConfig(
                roi_calibration=request.config.roi_calibration,
                prior_distribution=request.config.prior_distribution,
                max_iter=request.config.max_iter,
                seed=request.config.seed,
                extra_params=request.config.extra_params
            )
        else:
            config = MeridianConfig()
        
        # Check cache if enabled
        config_dict = config.__dict__
        cache_key = _build_cache_key(request.dataset_id, config_dict)
        
        cached_result = None
        if request.use_cache:
            cached_result = _get_cached_result(cache_key)
        
        if cached_result:
            logger.info(f"Using cached result for job {job_id}")
            _jobs[job_id] = {
                **_jobs[job_id],
                "status": "succeeded",
                "message": "Completed (cached)",
                "completed_at": datetime.utcnow().isoformat(),
                "progress_percent": 100,
                "result": cached_result,
                "cache_hit": True
            }
        else:
            # Update progress
            _jobs[job_id]["progress_percent"] = 10
            
            # Run Meridian
            meridian_output = run_meridian(
                df=prepared.df,
                meta=prepared.meta,
                config=config
            )
            
            _jobs[job_id]["progress_percent"] = 70
            
            # Parse output
            parsed = parse_meridian_output(meridian_output, request.dataset_id, job_id)
            
            _jobs[job_id]["progress_percent"] = 80
            
            # Build viz
            viz_spec = build_mmm_viz(parsed["mmm"])
            
            _jobs[job_id]["progress_percent"] = 90
            
            # Build complete result
            mmm_result = MMMResultData(**parsed["mmm"])
            summary = _generate_summary(mmm_result)
            
            latency_ms = (time.perf_counter() - start_time) * 1000
            
            result = {
                "summary": summary,
                "mmm": parsed["mmm"],
                "viz": {"plotly_spec": viz_spec},
                "metadata": {
                    "model": "meridian",
                    "dataset_id": request.dataset_id,
                    "job_id": job_id,
                    "cache_hit": False,
                    "latency_ms": latency_ms,
                    "completed_at": datetime.utcnow().isoformat()
                }
            }
            
            # Save result to job
            _jobs[job_id] = {
                **_jobs[job_id],
                "status": "succeeded",
                "message": "Completed successfully",
                "completed_at": datetime.utcnow().isoformat(),
                "progress_percent": 100,
                "result": result,
                "cache_hit": False
            }
            
            # Save to outputs folder
            outputs_dir = Path("MM_model/outputs")
            outputs_dir.mkdir(parents=True, exist_ok=True)
            output_path = outputs_dir / f"{job_id}.json"
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2, default=str)
            
            # Cache result
            _set_cached_result(cache_key, result)
            
            logger.info(f"Job {job_id} completed in {latency_ms:.2f}ms")
        
        return RunMMMResponse(
            job_id=job_id,
            status="succeeded",  # Synchronous for PoC
            message="Model completed successfully",
            estimated_time_seconds=None
        )
    
    except DataNotFound as e:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["message"] = str(e)
        logger.warning(f"Job {job_id} failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    
    except OptionalDependencyMissing as e:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["message"] = str(e)
        logger.warning(f"Job {job_id} failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    except Exception as e:
        _jobs[job_id]["status"] = "failed"
        _jobs[job_id]["message"] = str(e)
        logger.exception(f"Job {job_id} failed unexpectedly: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model run failed: {e}"
        )


@router.get("/status/{job_id}", response_model=JobStatusResponse)
def get_status(job_id: str) -> JobStatusResponse:
    """Get status of MMM job."""
    if job_id not in _jobs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    
    job = _jobs[job_id]
    return JobStatusResponse(
        job_id=job["job_id"],
        status=job["status"],
        message=job["message"],
        progress_percent=job.get("progress_percent"),
        created_at=job["created_at"],
        completed_at=job.get("completed_at")
    )


@router.get("/results/{job_id}", response_model=ResultResponse)
def get_results(job_id: str) -> ResultResponse:
    """Get results of completed MMM job."""
    if job_id not in _jobs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found"
        )
    
    job = _jobs[job_id]
    
    if job["status"] != "succeeded":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job {job_id} has not succeeded yet (status: {job['status']})"
        )
    
    result = job.get("result")
    if not result:
        # Try loading from disk
        output_path = Path("MM_model/outputs") / f"{job_id}.json"
        if output_path.exists():
            with open(output_path, "r") as f:
                result = json.load(f)
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Result for job {job_id} not found"
            )
    
    return ResultResponse(**result)


@router.post("/suggest-mapping", response_model=SuggestMappingResponse)
def suggest_mapping(request: SuggestMappingRequest) -> SuggestMappingResponse:
    """Auto-suggest column mapping for a CSV file (best-effort detection).
    
    This is a helper endpoint that analyzes your CSV and suggests which columns
    to use for date, KPI, channels, etc. The suggestions are heuristic-based
    and should be reviewed before use.
    
    Returns:
        Suggested mapping with confidence scores
    """
    logger.info(f"Generating mapping suggestions for {request.csv_path}")
    
    try:
        suggestions = suggest_mapping_fn(
            csv_path=request.csv_path,
            delimiter=request.delimiter,
            encoding=request.encoding
        )
        
        confidence = suggestions.pop("_confidence", {})
        overall_confidence = confidence.get("overall", 0)
        
        message = f"Auto-detected mapping with {overall_confidence:.0f}% confidence. "
        if overall_confidence < 50:
            message += "⚠️ Low confidence - please review carefully."
        elif overall_confidence < 80:
            message += "⚠️ Medium confidence - please verify suggestions."
        else:
            message += "✅ High confidence - suggestions look good."
        
        if not suggestions.get("date"):
            message += " ⚠️ Could not detect date column."
        if not suggestions.get("kpi"):
            message += " ⚠️ Could not detect KPI column."
        if not suggestions.get("channels"):
            message += " ⚠️ Could not detect any channels."
        
        logger.info(f"Mapping suggestions generated: confidence={overall_confidence:.0f}%")
        
        return SuggestMappingResponse(
            suggested_mapping=suggestions,
            confidence=confidence,
            message=message
        )
    
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.exception(f"Unexpected error suggesting mapping: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to suggest mapping: {e}"
        )


@router.get("/health")
def mmm_health():
    """Health check for MMM endpoints."""
    return {
        "status": "ok",
        "mmm_enabled": True,
        "stub_mode": run_meridian.__globals__.get("MERIDIAN_STUB", False),
        "jobs_count": len(_jobs),
        "cached_results": len(_result_cache)
    }
