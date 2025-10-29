"""Configuration settings for the application"""

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # Server settings
    HOST: str = Field(default="0.0.0.0", description="Host to bind the server")
    PORT: int = Field(default=8000, description="Port to bind the server")
    DEBUG: bool = Field(default=True, description="Debug mode")
    
    # Monitoring settings
    MONITORING_INTERVAL: int = Field(default=5, description="Monitoring interval in seconds")
    DATA_RETENTION_DAYS: int = Field(default=30, description="Data retention period in days")
    
    # ML settings
    MODEL_UPDATE_INTERVAL: int = Field(default=3600, description="Model update interval in seconds")
    PREDICTION_WINDOW: int = Field(default=300, description="Prediction window in seconds")
    
    # Database settings
    DATABASE_URL: str = Field(default="sqlite:///./system_monitor.db", description="Database URL")
    
    # Redis settings (optional)
    REDIS_URL: Optional[str] = Field(default=None, description="Redis URL for caching")
    
    # eBPF settings
    ENABLE_EBPF: bool = Field(default=True, description="Enable eBPF monitoring")
    EBPF_SAMPLE_RATE: int = Field(default=1000, description="eBPF sampling rate")
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"

settings = Settings()