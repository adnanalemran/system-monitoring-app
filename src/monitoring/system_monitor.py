"""System monitoring using psutil and eBPF"""

import asyncio
import psutil
import platform
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import deque
import logging

from src.api.models import SystemMetrics, ProcessInfo, EBPFEvent, SystemInfo
from src.monitoring.ebpf_monitor import EBPFMonitor
from src.config import settings

logger = logging.getLogger(__name__)

class SystemMonitor:
    def __init__(self):
        self.metrics_history = deque(maxlen=1000)  # Keep last 1000 metrics
        self.ebpf_events = deque(maxlen=5000)  # Keep last 5000 eBPF events
        self.ebpf_monitor = EBPFMonitor() if settings.ENABLE_EBPF else None
        self.is_monitoring = False
        
    async def start_monitoring(self):
        """Start continuous system monitoring"""
        self.is_monitoring = True
        logger.info("Starting system monitoring...")
        
        # Start eBPF monitoring if enabled
        if self.ebpf_monitor:
            await self.ebpf_monitor.start()
            
        # Start periodic metric collection
        while self.is_monitoring:
            try:
                metrics = await self.collect_metrics()
                self.metrics_history.append(metrics)
                
                # Collect eBPF events
                if self.ebpf_monitor:
                    events = await self.ebpf_monitor.get_recent_events()
                    self.ebpf_events.extend(events)
                    
                await asyncio.sleep(settings.MONITORING_INTERVAL)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(1)
                
    async def stop_monitoring(self):
        """Stop system monitoring"""
        self.is_monitoring = False
        if self.ebpf_monitor:
            await self.ebpf_monitor.stop()
        logger.info("System monitoring stopped")
        
    async def collect_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Memory metrics
        memory = psutil.virtual_memory()
        
        # Disk metrics (root partition)
        disk = psutil.disk_usage('/')
        
        # Network metrics
        network = psutil.net_io_counters()
        
        # Load average (Unix-like systems)
        try:
            load_avg = list(psutil.getloadavg())
        except AttributeError:
            # Windows doesn't have load average
            load_avg = [0.0, 0.0, 0.0]
        
        # Process count
        active_processes = len(psutil.pids())
        
        return SystemMetrics(
            timestamp=datetime.now(),
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_available=memory.available,
            memory_total=memory.total,
            disk_usage_percent=disk.percent,
            disk_free=disk.free,
            disk_total=disk.total,
            network_bytes_sent=network.bytes_sent,
            network_bytes_recv=network.bytes_recv,
            load_average=load_avg,
            active_processes=active_processes
        )
        
    async def get_current_metrics(self) -> SystemMetrics:
        """Get current system metrics"""
        return await self.collect_metrics()
        
    async def get_metrics_history(self, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """Get historical metrics within time range"""
        filtered_metrics = [
            metrics.model_dump() for metrics in self.metrics_history
            if start_time <= metrics.timestamp <= end_time
        ]
        return filtered_metrics
        
    async def get_top_processes(self, limit: int = 10) -> List[ProcessInfo]:
        """Get top processes by CPU and memory usage"""
        processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 
                                       'memory_info', 'status', 'create_time', 'cmdline']):
            try:
                pinfo = proc.info
                if pinfo['cpu_percent'] is None:
                    continue
                    
                process_info = ProcessInfo(
                    pid=pinfo['pid'],
                    name=pinfo['name'] or 'Unknown',
                    cpu_percent=pinfo['cpu_percent'] or 0.0,
                    memory_percent=pinfo['memory_percent'] or 0.0,
                    memory_rss=pinfo['memory_info'].rss if pinfo['memory_info'] else 0,
                    memory_vms=pinfo['memory_info'].vms if pinfo['memory_info'] else 0,
                    status=pinfo['status'],
                    create_time=datetime.fromtimestamp(pinfo['create_time']),
                    cmdline=pinfo['cmdline'] or []
                )
                processes.append(process_info)
                
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
                
        # Sort by CPU usage and return top N
        processes.sort(key=lambda x: x.cpu_percent, reverse=True)
        return processes[:limit]
        
    async def get_system_info(self) -> SystemInfo:
        """Get system information"""
        uname = platform.uname()
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        
        # CPU frequency
        try:
            cpu_freq = psutil.cpu_freq().current if psutil.cpu_freq() else 0.0
        except AttributeError:
            cpu_freq = 0.0
            
        return SystemInfo(
            hostname=uname.node,
            platform=uname.system,
            architecture=uname.machine,
            cpu_count=psutil.cpu_count(),
            cpu_freq=cpu_freq,
            total_memory=psutil.virtual_memory().total,
            boot_time=boot_time,
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            kernel_version=uname.release
        )
        
    async def get_ebpf_events(self, event_type: Optional[str] = None, limit: int = 100) -> List[EBPFEvent]:
        """Get eBPF events"""
        if not self.ebpf_monitor:
            return []
            
        events = list(self.ebpf_events)
        
        if event_type:
            events = [event for event in events if event.event_type == event_type]
            
        # Sort by timestamp (newest first) and limit
        events.sort(key=lambda x: x.timestamp, reverse=True)
        return events[:limit]