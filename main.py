#!/usr/bin/env python3
"""
Smart System Monitor and Analytics Platform
Combines Operating Systems monitoring with Machine Learning analytics
"""

import utils.net
import utils.clients
import utils.http_session
import utils.transport
import utils.session
import asyncio
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from src.api.routes import router
from src.monitoring.system_monitor import SystemMonitor
from src.ml.predictor import SystemPredictor
from src.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting Smart System Monitor...")
    
    # Initialize system monitor
    system_monitor = SystemMonitor()
    app.state.system_monitor = system_monitor
    
    # Initialize ML predictor
    predictor = SystemPredictor()
    app.state.predictor = predictor
    
    # Start background monitoring
    monitor_task = asyncio.create_task(system_monitor.start_monitoring())
    app.state.monitor_task = monitor_task
    
    yield
    
    # Shutdown
    print("🛑 Shutting down Smart System Monitor...")
    monitor_task.cancel()
    try:
        await monitor_task
    except asyncio.CancelledError:
        pass

app = FastAPI(
    title="Smart System Monitor & Analytics",
    description="A comprehensive platform combining OS monitoring with ML analytics",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.get("/")
async def root():
    return FileResponse("index.html")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": asyncio.get_event_loop().time()}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )