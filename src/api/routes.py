"""API routes for the system monitoring platform"""

from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from src.api.models import (
    SystemMetrics, 
    PredictionRequest, 
    PredictionResponse,
    AnalyticsResponse,
    ProcessInfo,
    ClusteringRequest,
    ClusteringResponse,
    ClusterPrediction,
    PCARequest,
    PCASummaryResponse,
    PCATransformResponse,
    PCAVisualizationResponse
)

router = APIRouter()

def get_system_monitor(request: Request):
    return request.app.state.system_monitor

def get_predictor(request: Request):
    return request.app.state.predictor

@router.get("/metrics/current", response_model=SystemMetrics)
async def get_current_metrics(monitor = Depends(get_system_monitor)):
    """Get current system metrics"""
    try:
        metrics = await monitor.get_current_metrics()
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics/history")
async def get_metrics_history(
    hours: int = 24,
    monitor = Depends(get_system_monitor)
):
    """Get historical system metrics"""
    try:
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        history = await monitor.get_metrics_history(start_time, end_time)
        return {"data": history, "period": f"{hours} hours"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/processes/top")
async def get_top_processes(
    limit: int = 10,
    monitor = Depends(get_system_monitor)
):
    """Get top processes by CPU/memory usage"""
    try:
        processes = await monitor.get_top_processes(limit)
        return {"processes": processes}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/predict", response_model=PredictionResponse)
async def predict_system_performance(
    request: PredictionRequest,
    predictor = Depends(get_predictor)
):
    """Predict system performance based on current metrics"""
    try:
        prediction = await predictor.predict(request)
        return prediction
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analytics/anomalies")
async def detect_anomalies(
    hours: int = 24,
    predictor = Depends(get_predictor)
):
    """Detect system anomalies in the specified time period"""
    try:
        anomalies = await predictor.detect_anomalies(hours)
        return {"anomalies": anomalies, "period": f"{hours} hours"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analytics/performance", response_model=AnalyticsResponse)
async def get_performance_analytics(
    hours: int = 24,
    predictor = Depends(get_predictor)
):
    """Get performance analytics and insights"""
    try:
        analytics = await predictor.get_performance_analytics(hours)
        return analytics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system/info")
async def get_system_info(monitor = Depends(get_system_monitor)):
    """Get system information"""
    try:
        info = await monitor.get_system_info()
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ebpf/events")
async def get_ebpf_events(
    event_type: Optional[str] = None,
    limit: int = 100,
    monitor = Depends(get_system_monitor)
):
    """Get eBPF events"""
    try:
        events = await monitor.get_ebpf_events(event_type, limit)
        return {"events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clustering/train", response_model=ClusteringResponse)
async def train_clustering(
    request: ClusteringRequest,
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Train k-Means clustering model on historical data"""
    try:
        # Get historical data
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=request.hours)
        historical_data = await monitor.get_metrics_history(start_time, end_time)
        
        if not historical_data:
            raise HTTPException(status_code=400, detail="No historical data available")
        
        # Train clustering
        result = await predictor.train_clustering(historical_data, request.n_clusters)
        
        # Get current cluster prediction
        current_metrics = await monitor.get_current_metrics()
        current_cluster = None
        if result.get("status") == "success":
            try:
                cluster_pred = await predictor.predict_cluster(current_metrics.model_dump())
                current_cluster = ClusterPrediction(**cluster_pred)
            except Exception:
                pass
        
        return ClusteringResponse(
            status=result.get("status", "error"),
            n_clusters=result.get("n_clusters", request.n_clusters),
            n_samples=result.get("n_samples", 0),
            silhouette_score=result.get("silhouette_score"),
            davies_bouldin_score=result.get("davies_bouldin_score"),
            cluster_analysis=result.get("cluster_analysis"),
            current_cluster=current_cluster,
            generated_at=datetime.now()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clustering/predict")
async def predict_cluster(
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Predict cluster for current system metrics"""
    try:
        if not predictor.clustering.is_trained:
            raise HTTPException(status_code=400, detail="Clustering model not trained. Train it first using /clustering/train")
        
        current_metrics = await monitor.get_current_metrics()
        cluster_pred = await predictor.predict_cluster(current_metrics.model_dump())
        return {"prediction": cluster_pred, "timestamp": datetime.now()}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clustering/summary")
async def get_clustering_summary(predictor = Depends(get_predictor)):
    """Get clustering model summary"""
    try:
        summary = await predictor.get_clustering_summary()
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/clustering/optimal")
async def find_optimal_clusters(
    hours: int = 24,
    max_k: int = 8,
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Find optimal number of clusters using elbow method"""
    try:
        # Get historical data
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        historical_data = await monitor.get_metrics_history(start_time, end_time)
        
        if not historical_data:
            raise HTTPException(status_code=400, detail="No historical data available")
        
        result = await predictor.find_optimal_clusters(historical_data, max_k)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/pca/fit", response_model=PCASummaryResponse)
async def fit_pca(
    request: PCARequest,
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Fit PCA model on historical data"""
    try:
        # Get historical data
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=request.hours)
        historical_data = await monitor.get_metrics_history(start_time, end_time)
        
        if not historical_data:
            raise HTTPException(status_code=400, detail="No historical data available")
        
        # Fit PCA
        result = await predictor.fit_pca(
            historical_data, 
            request.n_components, 
            request.variance_threshold
        )
        
        if result.get("status") != "success":
            raise HTTPException(status_code=400, detail=result.get("message", "Failed to fit PCA"))
        
        # Get summary
        summary = await predictor.get_pca_summary()
        
        return PCASummaryResponse(
            status=result.get("status", "error"),
            n_components=result.get("n_components", 0),
            n_original_features=result.get("n_original_features", 0),
            total_variance_explained=result.get("variance_explained", 0.0),
            variance_per_component=result.get("variance_per_component", []),
            feature_importance=summary.get("feature_importance", {}),
            reduction_ratio=result.get("reduction_ratio", 0.0),
            generated_at=datetime.now()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pca/transform", response_model=PCATransformResponse)
async def transform_with_pca(
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Transform current system metrics to principal components"""
    try:
        if not predictor.pca.is_fitted:
            raise HTTPException(status_code=400, detail="PCA model not fitted. Fit it first using /pca/fit")
        
        current_metrics = await monitor.get_current_metrics()
        transformed = await predictor.transform_with_pca(current_metrics.model_dump())
        
        summary = await predictor.get_pca_summary()
        
        return PCATransformResponse(
            components=transformed["components"],
            component_names=transformed["component_names"],
            variance_explained=transformed["variance_explained"],
            original_features=summary.get("original_features", [])
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pca/summary")
async def get_pca_summary(predictor = Depends(get_predictor)):
    """Get PCA model summary"""
    try:
        summary = await predictor.get_pca_summary()
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pca/visualization", response_model=PCAVisualizationResponse)
async def get_pca_visualization(
    hours: int = 24,
    pc1: int = 0,
    pc2: int = 1,
    predictor = Depends(get_predictor),
    monitor = Depends(get_system_monitor)
):
    """Get PCA visualization data for 2D plotting"""
    try:
        if not predictor.pca.is_fitted:
            raise HTTPException(status_code=400, detail="PCA model not fitted. Fit it first using /pca/fit")
        
        # Get historical data
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        historical_data = await monitor.get_metrics_history(start_time, end_time)
        
        if not historical_data:
            raise HTTPException(status_code=400, detail="No historical data available")
        
        visualization = await predictor.get_pca_visualization(historical_data, (pc1, pc2))
        
        return PCAVisualizationResponse(**visualization)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))