"""Data processing pipeline for real-time system analytics"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
from collections import deque
import json

from src.api.models import SystemMetrics, EBPFEvent
from src.config import settings

logger = logging.getLogger(__name__)

class DataPipeline:
    def __init__(self):
        self.raw_metrics = deque(maxlen=10000)
        self.processed_metrics = deque(maxlen=5000)
        self.ebpf_events = deque(maxlen=10000)
        self.aggregated_data = {}
        self.is_running = False
        
    async def start(self):
        """Start the data processing pipeline"""
        self.is_running = True
        logger.info("Starting data processing pipeline...")
        
        # Start processing tasks
        asyncio.create_task(self._process_metrics())
        asyncio.create_task(self._aggregate_data())
        asyncio.create_task(self._cleanup_old_data())
        
    async def stop(self):
        """Stop the data processing pipeline"""
        self.is_running = False
        logger.info("Data processing pipeline stopped")
        
    async def ingest_metric(self, metric: SystemMetrics):
        """Ingest a new system metric"""
        self.raw_metrics.append(metric)
        
    async def ingest_ebpf_event(self, event: EBPFEvent):
        """Ingest a new eBPF event"""
        self.ebpf_events.append(event)
        
    async def _process_metrics(self):
        """Process raw metrics into analytical format"""
        while self.is_running:
            try:
                if len(self.raw_metrics) > 0:
                    # Convert to DataFrame for processing
                    metrics_data = [metric.model_dump() for metric in self.raw_metrics]
                    df = pd.DataFrame(metrics_data)
                    
                    if not df.empty:
                        # Process the data
                        processed_df = await self._apply_transformations(df)
                        
                        # Store processed metrics
                        for _, row in processed_df.iterrows():
                            self.processed_metrics.append(row.to_dict())
                            
                        # Clear processed raw metrics
                        self.raw_metrics.clear()
                        
                await asyncio.sleep(10)  # Process every 10 seconds
                
            except Exception as e:
                logger.error(f"Error processing metrics: {e}")
                await asyncio.sleep(5)
                
    async def _apply_transformations(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply various data transformations"""
        df = df.copy()
        
        # Convert timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Add time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['minute'] = df['timestamp'].dt.minute
        df['is_weekend'] = df['day_of_week'].isin([5, 6])
        df['is_business_hours'] = df['hour'].between(9, 17)
        
        # Calculate derived metrics
        df['memory_used_gb'] = (df['memory_total'] - df['memory_available']) / (1024**3)
        df['disk_used_gb'] = (df['disk_total'] - df['disk_free']) / (1024**3)
        df['network_total_bytes'] = df['network_bytes_sent'] + df['network_bytes_recv']
        
        # Calculate rolling statistics
        numeric_cols = ['cpu_percent', 'memory_percent', 'disk_usage_percent']
        for col in numeric_cols:
            if col in df.columns:
                df[f'{col}_rolling_mean_5'] = df[col].rolling(window=5, min_periods=1).mean()
                df[f'{col}_rolling_std_5'] = df[col].rolling(window=5, min_periods=1).std().fillna(0)
                df[f'{col}_rolling_mean_15'] = df[col].rolling(window=15, min_periods=1).mean()
        
        # Calculate rates of change
        for col in numeric_cols:
            if col in df.columns:
                df[f'{col}_rate_of_change'] = df[col].pct_change().fillna(0)
        
        # Add performance indicators
        df['performance_score'] = await self._calculate_performance_score(df)
        df['resource_pressure'] = await self._calculate_resource_pressure(df)
        
        return df
        
    async def _calculate_performance_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculate overall system performance score"""
        scores = []
        
        for _, row in df.iterrows():
            cpu_score = max(0, 100 - row['cpu_percent'])
            memory_score = max(0, 100 - row['memory_percent'])
            disk_score = max(0, 100 - row['disk_usage_percent'])
            
            # Weighted average
            performance_score = (
                cpu_score * 0.4 +
                memory_score * 0.4 +
                disk_score * 0.2
            )
            scores.append(performance_score)
            
        return pd.Series(scores)
        
    async def _calculate_resource_pressure(self, df: pd.DataFrame) -> pd.Series:
        """Calculate resource pressure indicator"""
        pressures = []
        
        for _, row in df.iterrows():
            cpu_pressure = row['cpu_percent'] / 100
            memory_pressure = row['memory_percent'] / 100
            disk_pressure = row['disk_usage_percent'] / 100
            
            # Combined pressure metric
            resource_pressure = (
                cpu_pressure * 0.5 +
                memory_pressure * 0.3 +
                disk_pressure * 0.2
            )
            pressures.append(resource_pressure)
            
        return pd.Series(pressures)
        
    async def _aggregate_data(self):
        """Aggregate processed data into different time windows"""
        while self.is_running:
            try:
                if len(self.processed_metrics) > 0:
                    # Convert to DataFrame
                    df = pd.DataFrame(list(self.processed_metrics))
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                    
                    # Create aggregations
                    await self._create_hourly_aggregation(df)
                    await self._create_daily_aggregation(df)
                    await self._create_real_time_stats(df)
                    
                await asyncio.sleep(300)  # Aggregate every 5 minutes
                
            except Exception as e:
                logger.error(f"Error aggregating data: {e}")
                await asyncio.sleep(60)
                
    async def _create_hourly_aggregation(self, df: pd.DataFrame):
        """Create hourly aggregated statistics"""
        if df.empty:
            return
            
        # Group by hour
        df_hourly = df.set_index('timestamp').resample('H').agg({
            'cpu_percent': ['mean', 'max', 'min', 'std'],
            'memory_percent': ['mean', 'max', 'min', 'std'],
            'disk_usage_percent': ['mean', 'max', 'min'],
            'network_total_bytes': 'sum',
            'active_processes': 'mean',
            'performance_score': 'mean',
            'resource_pressure': 'mean'
        }).fillna(0)
        
        # Flatten column names
        df_hourly.columns = ['_'.join(col).strip() for col in df_hourly.columns]
        
        # Store in aggregated data
        self.aggregated_data['hourly'] = df_hourly.to_dict('index')
        
    async def _create_daily_aggregation(self, df: pd.DataFrame):
        """Create daily aggregated statistics"""
        if df.empty:
            return
            
        # Group by day
        df_daily = df.set_index('timestamp').resample('D').agg({
            'cpu_percent': ['mean', 'max', 'min'],
            'memory_percent': ['mean', 'max', 'min'],
            'disk_usage_percent': ['mean', 'max', 'min'],
            'network_total_bytes': 'sum',
            'active_processes': 'mean',
            'performance_score': 'mean'
        }).fillna(0)
        
        # Flatten column names
        df_daily.columns = ['_'.join(col).strip() for col in df_daily.columns]
        
        # Store in aggregated data
        self.aggregated_data['daily'] = df_daily.to_dict('index')
        
    async def _create_real_time_stats(self, df: pd.DataFrame):
        """Create real-time statistics"""
        if df.empty:
            return
            
        # Get last hour of data
        last_hour = datetime.now() - timedelta(hours=1)
        recent_df = df[df['timestamp'] > last_hour]
        
        if recent_df.empty:
            return
            
        stats = {
            'timestamp': datetime.now().isoformat(),
            'data_points': len(recent_df),
            'avg_cpu': float(recent_df['cpu_percent'].mean()),
            'avg_memory': float(recent_df['memory_percent'].mean()),
            'avg_disk': float(recent_df['disk_usage_percent'].mean()),
            'peak_cpu': float(recent_df['cpu_percent'].max()),
            'peak_memory': float(recent_df['memory_percent'].max()),
            'avg_performance_score': float(recent_df['performance_score'].mean()),
            'avg_resource_pressure': float(recent_df['resource_pressure'].mean())
        }
        
        self.aggregated_data['real_time'] = stats
        
    async def _cleanup_old_data(self):
        """Clean up old data based on retention policy"""
        while self.is_running:
            try:
                cutoff_time = datetime.now() - timedelta(days=settings.DATA_RETENTION_DAYS)
                
                # Clean processed metrics
                if self.processed_metrics:
                    cleaned_metrics = deque(maxlen=5000)
                    for metric in self.processed_metrics:
                        if pd.to_datetime(metric['timestamp']) > cutoff_time:
                            cleaned_metrics.append(metric)
                    self.processed_metrics = cleaned_metrics
                
                # Clean eBPF events
                if self.ebpf_events:
                    cleaned_events = deque(maxlen=10000)
                    for event in self.ebpf_events:
                        if event.timestamp > cutoff_time:
                            cleaned_events.append(event)
                    self.ebpf_events = cleaned_events
                    
                logger.info(f"Cleaned up data older than {settings.DATA_RETENTION_DAYS} days")
                
            except Exception as e:
                logger.error(f"Error cleaning up data: {e}")
                
            # Run cleanup daily
            await asyncio.sleep(86400)
            
    async def get_aggregated_data(self, aggregation_level: str = 'hourly') -> Dict[str, Any]:
        """Get aggregated data"""
        return self.aggregated_data.get(aggregation_level, {})
        
    async def get_real_time_stats(self) -> Dict[str, Any]:
        """Get real-time statistics"""
        return self.aggregated_data.get('real_time', {})
        
    async def export_data(self, format_type: str = 'json', time_range: Optional[int] = None) -> str:
        """Export processed data in various formats"""
        try:
            # Get data for export
            if time_range:
                cutoff_time = datetime.now() - timedelta(hours=time_range)
                export_data = [
                    metric for metric in self.processed_metrics
                    if pd.to_datetime(metric['timestamp']) > cutoff_time
                ]
            else:
                export_data = list(self.processed_metrics)
                
            if format_type.lower() == 'json':
                return json.dumps(export_data, indent=2, default=str)
            elif format_type.lower() == 'csv':
                df = pd.DataFrame(export_data)
                return df.to_csv(index=False)
            else:
                raise ValueError(f"Unsupported format: {format_type}")
                
        except Exception as e:
            logger.error(f"Error exporting data: {e}")
            raise
            
    async def get_data_quality_metrics(self) -> Dict[str, Any]:
        """Get data quality metrics"""
        try:
            if not self.processed_metrics:
                return {"status": "no_data"}
                
            df = pd.DataFrame(list(self.processed_metrics))
            
            quality_metrics = {
                "total_records": len(df),
                "completeness": {
                    col: (1 - df[col].isnull().sum() / len(df)) * 100
                    for col in df.columns if df[col].dtype in ['int64', 'float64']
                },
                "data_freshness": {
                    "latest_timestamp": df['timestamp'].max(),
                    "oldest_timestamp": df['timestamp'].min(),
                    "time_span_hours": (pd.to_datetime(df['timestamp'].max()) - 
                                      pd.to_datetime(df['timestamp'].min())).total_seconds() / 3600
                },
                "anomaly_indicators": {
                    "negative_values": (df.select_dtypes(include=[np.number]) < 0).sum().sum(),
                    "extreme_values": len(df[(df['cpu_percent'] > 100) | (df['memory_percent'] > 100)])
                }
            }
            
            return quality_metrics
            
        except Exception as e:
            logger.error(f"Error calculating data quality metrics: {e}")
            return {"status": "error", "message": str(e)}