"""Utility functions and helpers"""

import asyncio
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import json

def setup_logging(level: str = "INFO") -> logging.Logger:
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('system_monitor.log')
        ]
    )
    return logging.getLogger(__name__)

def format_bytes(bytes_value: int) -> str:
    """Format bytes into human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f} PB"

def format_timestamp(timestamp: datetime) -> str:
    """Format timestamp for display"""
    return timestamp.strftime("%Y-%m-%d %H:%M:%S")

def calculate_uptime(boot_time: datetime) -> str:
    """Calculate system uptime"""
    uptime_seconds = (datetime.now() - boot_time).total_seconds()
    days = int(uptime_seconds // 86400)
    hours = int((uptime_seconds % 86400) // 3600)
    minutes = int((uptime_seconds % 3600) // 60)
    
    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero"""
    try:
        return numerator / denominator if denominator != 0 else default
    except (TypeError, ValueError):
        return default

def validate_percentage(value: float) -> float:
    """Validate and clamp percentage values"""
    return max(0.0, min(100.0, float(value)))

async def retry_async(func, max_retries: int = 3, delay: float = 1.0, *args, **kwargs):
    """Retry an async function with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(delay * (2 ** attempt))

def deep_merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """Deep merge two dictionaries"""
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
            
    return result

def sanitize_json(obj: Any) -> Any:
    """Sanitize object for JSON serialization"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, bytes):
        return obj.decode('utf-8', errors='replace')
    elif hasattr(obj, '__dict__'):
        return {k: sanitize_json(v) for k, v in obj.__dict__.items()}
    elif isinstance(obj, (list, tuple)):
        return [sanitize_json(item) for item in obj]
    elif isinstance(obj, dict):
        return {k: sanitize_json(v) for k, v in obj.items()}
    else:
        try:
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            return str(obj)

class CircularBuffer:
    """Thread-safe circular buffer for storing time-series data"""
    
    def __init__(self, maxsize: int):
        self.maxsize = maxsize
        self.buffer = []
        self.lock = asyncio.Lock()
        
    async def append(self, item: Any):
        """Add item to buffer"""
        async with self.lock:
            self.buffer.append(item)
            if len(self.buffer) > self.maxsize:
                self.buffer.pop(0)
                
    async def get_all(self) -> List[Any]:
        """Get all items in buffer"""
        async with self.lock:
            return self.buffer.copy()
            
    async def get_last(self, n: int) -> List[Any]:
        """Get last n items"""
        async with self.lock:
            return self.buffer[-n:] if n <= len(self.buffer) else self.buffer.copy()
            
    async def clear(self):
        """Clear the buffer"""
        async with self.lock:
            self.buffer.clear()
            
    async def size(self) -> int:
        """Get current buffer size"""
        async with self.lock:
            return len(self.buffer)

class PerformanceTimer:
    """Context manager for measuring execution time"""
    
    def __init__(self, name: str = "operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
        
    def __enter__(self):
        self.start_time = datetime.now()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = datetime.now()
        
    @property
    def duration(self) -> float:
        """Get duration in seconds"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0
        
    def __str__(self):
        return f"{self.name}: {self.duration:.4f}s"

def get_system_health_status(cpu_percent: float, memory_percent: float, disk_percent: float) -> str:
    """Determine overall system health status"""
    if cpu_percent > 90 or memory_percent > 95 or disk_percent > 95:
        return "critical"
    elif cpu_percent > 80 or memory_percent > 85 or disk_percent > 85:
        return "warning"
    elif cpu_percent > 70 or memory_percent > 75 or disk_percent > 75:
        return "moderate"
    else:
        return "healthy"

def calculate_trend(values: List[float], window: int = 5) -> str:
    """Calculate trend direction for a list of values"""
    if len(values) < window:
        return "insufficient_data"
        
    recent_values = values[-window:]
    if len(recent_values) < 2:
        return "stable"
        
    # Calculate simple linear trend
    x = list(range(len(recent_values)))
    y = recent_values
    
    # Simple linear regression slope
    n = len(x)
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(x[i] * y[i] for i in range(n))
    sum_x2 = sum(x[i] ** 2 for i in range(n))
    
    slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
    
    if slope > 0.1:
        return "increasing"
    elif slope < -0.1:
        return "decreasing"
    else:
        return "stable"