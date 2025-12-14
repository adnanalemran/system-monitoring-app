"""Pydantic models for API requests and responses"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

class MetricType(str, Enum):
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"

class SystemMetrics(BaseModel):
    timestamp: datetime
    cpu_percent: float = Field(..., ge=0, le=100, description="CPU usage percentage")
    memory_percent: float = Field(..., ge=0, le=100, description="Memory usage percentage")
    memory_available: int = Field(..., ge=0, description="Available memory in bytes")
    memory_total: int = Field(..., ge=0, description="Total memory in bytes")
    disk_usage_percent: float = Field(..., ge=0, le=100, description="Disk usage percentage")
    disk_free: int = Field(..., ge=0, description="Free disk space in bytes")
    disk_total: int = Field(..., ge=0, description="Total disk space in bytes")
    network_bytes_sent: int = Field(..., ge=0, description="Network bytes sent")
    network_bytes_recv: int = Field(..., ge=0, description="Network bytes received")
    load_average: List[float] = Field(..., description="System load average [1m, 5m, 15m]")
    active_processes: int = Field(..., ge=0, description="Number of active processes")

class ProcessInfo(BaseModel):
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    memory_rss: int
    memory_vms: int
    status: str
    create_time: datetime
    cmdline: List[str]

class PredictionRequest(BaseModel):
    metric_type: MetricType
    prediction_horizon: int = Field(default=300, ge=60, le=3600, description="Prediction horizon in seconds")
    include_confidence: bool = Field(default=True, description="Include confidence intervals")

class PredictionResponse(BaseModel):
    metric_type: MetricType
    prediction_horizon: int
    predicted_values: List[float]
    timestamps: List[datetime]
    confidence_lower: Optional[List[float]] = None
    confidence_upper: Optional[List[float]] = None
    model_accuracy: float
    generated_at: datetime

class AnomalyEvent(BaseModel):
    timestamp: datetime
    metric_type: MetricType
    severity: str = Field(..., pattern="^(low|medium|high|critical)$")
    description: str
    actual_value: float
    expected_value: float
    deviation_score: float

class AnalyticsResponse(BaseModel):
    period_start: datetime
    period_end: datetime
    avg_cpu_usage: float
    avg_memory_usage: float
    avg_disk_usage: float
    peak_cpu_usage: float
    peak_memory_usage: float
    total_network_traffic: int
    anomaly_count: int
    performance_score: float = Field(..., ge=0, le=100)
    recommendations: List[str]

class EBPFEvent(BaseModel):
    timestamp: datetime
    event_type: str
    pid: int
    comm: str
    details: Dict[str, Any]
    duration_ns: Optional[int] = None

class SystemInfo(BaseModel):
    hostname: str
    platform: str
    architecture: str
    cpu_count: int
    cpu_freq: float
    total_memory: int
    boot_time: datetime
    python_version: str
    kernel_version: str

class ClusteringRequest(BaseModel):
    n_clusters: int = Field(default=3, ge=2, le=10, description="Number of clusters")
    hours: int = Field(default=24, ge=1, le=168, description="Hours of historical data to use")

class ClusterPrediction(BaseModel):
    cluster_id: int
    cluster_name: str
    distance_to_centroid: float
    confidence: float

class ClusteringResponse(BaseModel):
    status: str
    n_clusters: int
    n_samples: int
    silhouette_score: Optional[float] = None
    davies_bouldin_score: Optional[float] = None
    cluster_analysis: Optional[Dict[str, Any]] = None
    current_cluster: Optional[ClusterPrediction] = None
    generated_at: datetime

class PCARequest(BaseModel):
    n_components: Optional[int] = Field(default=None, ge=2, description="Number of components (None for auto)")
    variance_threshold: float = Field(default=0.95, ge=0.5, le=1.0, description="Minimum variance to retain")
    hours: int = Field(default=24, ge=1, le=168, description="Hours of historical data to use")

class PCATransformResponse(BaseModel):
    components: List[float]
    component_names: List[str]
    variance_explained: Dict[str, float]
    original_features: List[str]

class PCASummaryResponse(BaseModel):
    status: str
    n_components: int
    n_original_features: int
    total_variance_explained: float
    variance_per_component: List[float]
    feature_importance: Dict[str, Dict[str, float]]
    reduction_ratio: float
    generated_at: datetime

class PCAVisualizationResponse(BaseModel):
    points: List[Dict[str, Any]]
    variance_explained: Dict[str, float]
    component_names: Dict[str, str]