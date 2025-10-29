"""API routes for the system monitoring platform"""

from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from src.api.models import (
    SystemMetrics, 
    PredictionRequest, 
    PredictionResponse,
    AnalyticsResponse,
    ProcessInfo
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