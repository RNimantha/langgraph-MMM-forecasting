"""Application settings and configuration."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Application mode
    app_mode: str = Field(default="microservice", env="APP_MODE")
    app_env: str = Field(default="dev", env="APP_ENV")  # dev, qa, prod
    
    # Server settings
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8080, env="PORT")
    reload: bool = Field(default=False, env="RELOAD")
    
    # Redis settings
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    
    # Model settings
    meridian_stub: bool = Field(default=True, env="MERIDIAN_STUB")
    
    # Paths
    output_dir: str = Field(default="runs", env="OUTPUT_DIR")
    artifacts_dir: str = Field(default="artifacts", env="ARTIFACTS_DIR")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    class Config:
        """Pydantic config."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
