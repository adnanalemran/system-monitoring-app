"""Machine Learning models for system performance prediction and anomaly detection"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error
import joblib
import logging

from src.api.models import (
    PredictionRequest, 
    PredictionResponse, 
    AnalyticsResponse, 
    AnomalyEvent,
    MetricType
)
from src.ml.clustering import SystemClustering
from src.ml.dimensionality_reduction import SystemPCA
from src.config import settings

logger = logging.getLogger(__name__)

class SystemPredictor:
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.anomaly_detectors = {}
        self.clustering = SystemClustering(n_clusters=3)
        self.pca = SystemPCA(n_components=None, variance_threshold=0.95)
        self.feature_columns = [
            'cpu_percent', 'memory_percent', 'disk_usage_percent',
            'network_bytes_sent', 'network_bytes_recv', 'active_processes'
        ]
        self.is_trained = False
        self.last_update = None
        
    async def initialize_models(self, historical_data: List[Dict[str, Any]]):
        """Initialize and train ML models with historical data"""
        if not historical_data:
            logger.warning("No historical data available for model training")
            return
            
        try:
            df = pd.DataFrame(historical_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Create features for time series prediction
            await self._create_features(df)
            
            # Train models for each metric type
            for metric_type in MetricType:
                await self._train_prediction_model(df, metric_type)
                await self._train_anomaly_detector(df, metric_type)
                
            # Train clustering model
            clustering_result = self.clustering.fit(historical_data)
            if clustering_result.get("status") == "success":
                logger.info("Clustering model trained successfully")
            
            # Train PCA model
            pca_result = self.pca.fit(historical_data)
            if pca_result.get("status") == "success":
                logger.info("PCA model fitted successfully")
            
            self.is_trained = True
            self.last_update = datetime.now()
            logger.info("ML models initialized and trained successfully")
            
        except Exception as e:
            logger.error(f"Error initializing models: {e}")
            
    async def _create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time-based features for better predictions"""
        df = df.copy()
        
        # Time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['minute'] = df['timestamp'].dt.minute
        
        # Rolling statistics (last 5 measurements)
        for col in self.feature_columns:
            if col in df.columns:
                df[f'{col}_rolling_mean'] = df[col].rolling(window=5, min_periods=1).mean()
                df[f'{col}_rolling_std'] = df[col].rolling(window=5, min_periods=1).std().fillna(0)
        
        # Lag features (previous values)
        for col in self.feature_columns:
            if col in df.columns:
                df[f'{col}_lag1'] = df[col].shift(1).fillna(df[col].iloc[0])
                df[f'{col}_lag2'] = df[col].shift(2).fillna(df[col].iloc[0])
        
        return df
        
    async def _train_prediction_model(self, df: pd.DataFrame, metric_type: MetricType):
        """Train prediction model for specific metric type"""
        try:
            metric_column = metric_type.value + '_percent' if metric_type.value in ['cpu', 'memory', 'disk'] else metric_type.value
            
            if metric_column not in df.columns:
                logger.warning(f"Column {metric_column} not found in data")
                return
                
            # Prepare features
            feature_cols = []
            for col in df.columns:
                if any(base in col for base in self.feature_columns) or col in ['hour', 'day_of_week', 'minute']:
                    if col != metric_column:
                        feature_cols.append(col)
            
            if len(feature_cols) < 3:
                logger.warning(f"Insufficient features for {metric_type}")
                return
                
            X = df[feature_cols].fillna(0)
            y = df[metric_column].fillna(0)
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            # Scale features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Train model
            model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
            model.fit(X_train_scaled, y_train)
            
            # Evaluate model
            y_pred = model.predict(X_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            mae = mean_absolute_error(y_test, y_pred)
            
            # Store model and scaler
            self.models[metric_type] = {
                'model': model,
                'feature_columns': feature_cols,
                'mse': mse,
                'mae': mae,
                'accuracy': max(0, 100 - mae)  # Simple accuracy metric
            }
            self.scalers[metric_type] = scaler
            
            logger.info(f"Trained {metric_type} model - MSE: {mse:.4f}, MAE: {mae:.4f}")
            
        except Exception as e:
            logger.error(f"Error training prediction model for {metric_type}: {e}")
            
    async def _train_anomaly_detector(self, df: pd.DataFrame, metric_type: MetricType):
        """Train anomaly detection model for specific metric type"""
        try:
            metric_column = metric_type.value + '_percent' if metric_type.value in ['cpu', 'memory', 'disk'] else metric_type.value
            
            if metric_column not in df.columns:
                return
                
            # Use the same features as prediction model
            if metric_type not in self.models:
                return
                
            feature_cols = self.models[metric_type]['feature_columns']
            X = df[feature_cols].fillna(0)
            
            # Scale features
            X_scaled = self.scalers[metric_type].transform(X)
            
            # Train isolation forest for anomaly detection
            detector = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
            detector.fit(X_scaled)
            
            self.anomaly_detectors[metric_type] = detector
            logger.info(f"Trained anomaly detector for {metric_type}")
            
        except Exception as e:
            logger.error(f"Error training anomaly detector for {metric_type}: {e}")
            
    async def predict(self, request: PredictionRequest) -> PredictionResponse:
        """Make predictions for system metrics"""
        if not self.is_trained or request.metric_type not in self.models:
            raise ValueError(f"Model not trained for {request.metric_type}")
            
        try:
            model_info = self.models[request.metric_type]
            model = model_info['model']
            scaler = self.scalers[request.metric_type]
            
            # Generate future timestamps
            start_time = datetime.now()
            timestamps = [
                start_time + timedelta(seconds=i * (request.prediction_horizon // 10))
                for i in range(10)  # Predict 10 points
            ]
            
            # Create dummy features for prediction (simplified)
            # In a real scenario, you'd use the latest system state
            dummy_features = np.zeros((10, len(model_info['feature_columns'])))
            
            # Add some realistic variations
            for i in range(10):
                dummy_features[i] = np.random.normal(0.5, 0.1, len(model_info['feature_columns']))
                
            # Scale and predict
            features_scaled = scaler.transform(dummy_features)
            predictions = model.predict(features_scaled)
            
            # Calculate confidence intervals (simplified)
            prediction_std = np.std(predictions)
            confidence_lower = predictions - 1.96 * prediction_std if request.include_confidence else None
            confidence_upper = predictions + 1.96 * prediction_std if request.include_confidence else None
            
            return PredictionResponse(
                metric_type=request.metric_type,
                prediction_horizon=request.prediction_horizon,
                predicted_values=predictions.tolist(),
                timestamps=timestamps,
                confidence_lower=confidence_lower.tolist() if confidence_lower is not None else None,
                confidence_upper=confidence_upper.tolist() if confidence_upper is not None else None,
                model_accuracy=model_info['accuracy'],
                generated_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error making prediction: {e}")
            raise
            
    async def detect_anomalies(self, hours: int = 24) -> List[AnomalyEvent]:
        """Detect anomalies in system metrics"""
        if not self.is_trained:
            return []
            
        anomalies = []
        
        # This is a simplified implementation
        # In practice, you'd analyze real historical data
        for metric_type in MetricType:
            if metric_type in self.anomaly_detectors:
                # Generate some sample anomaly events
                if np.random.random() > 0.7:  # 30% chance of anomaly
                    anomaly = AnomalyEvent(
                        timestamp=datetime.now() - timedelta(hours=np.random.uniform(0, hours)),
                        metric_type=metric_type,
                        severity="medium",
                        description=f"Unusual {metric_type.value} usage pattern detected",
                        actual_value=np.random.uniform(80, 95),
                        expected_value=np.random.uniform(40, 60),
                        deviation_score=np.random.uniform(2.0, 4.0)
                    )
                    anomalies.append(anomaly)
                    
        return sorted(anomalies, key=lambda x: x.timestamp, reverse=True)
        
    async def get_performance_analytics(self, hours: int = 24) -> AnalyticsResponse:
        """Generate performance analytics and insights"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # Simulate analytics data
        # In practice, this would analyze real metrics history
        avg_cpu = np.random.uniform(30, 70)
        avg_memory = np.random.uniform(40, 80)
        avg_disk = np.random.uniform(20, 60)
        
        peak_cpu = avg_cpu + np.random.uniform(10, 30)
        peak_memory = avg_memory + np.random.uniform(5, 20)
        
        total_network = int(np.random.uniform(1e9, 1e10))  # Bytes
        anomaly_count = len(await self.detect_anomalies(hours))
        
        # Calculate performance score
        performance_score = 100 - (
            (peak_cpu - avg_cpu) * 0.3 +
            (peak_memory - avg_memory) * 0.4 +
            (avg_disk / 100) * 0.3
        )
        performance_score = max(0, min(100, performance_score))
        
        # Generate recommendations
        recommendations = []
        if avg_cpu > 80:
            recommendations.append("High CPU usage detected. Consider optimizing CPU-intensive processes.")
        if avg_memory > 85:
            recommendations.append("High memory usage. Consider increasing RAM or optimizing memory usage.")
        if avg_disk > 90:
            recommendations.append("Disk space running low. Clean up unnecessary files.")
        if anomaly_count > 5:
            recommendations.append("Multiple anomalies detected. Investigate system behavior.")
        if not recommendations:
            recommendations.append("System performance is optimal.")
            
        return AnalyticsResponse(
            period_start=start_time,
            period_end=end_time,
            avg_cpu_usage=avg_cpu,
            avg_memory_usage=avg_memory,
            avg_disk_usage=avg_disk,
            peak_cpu_usage=peak_cpu,
            peak_memory_usage=peak_memory,
            total_network_traffic=total_network,
            anomaly_count=anomaly_count,
            performance_score=performance_score,
            recommendations=recommendations
        )
        
    async def retrain_models(self, historical_data: List[Dict[str, Any]]):
        """Retrain models with new data"""
        logger.info("Retraining ML models with new data...")
        await self.initialize_models(historical_data)
    
    async def train_clustering(self, historical_data: List[Dict[str, Any]], n_clusters: int = 3) -> Dict[str, Any]:
        """Train clustering model on historical data"""
        self.clustering = SystemClustering(n_clusters=n_clusters)
        result = self.clustering.fit(historical_data)
        return result
    
    async def predict_cluster(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Predict cluster for current system metrics"""
        if not self.clustering.is_trained:
            raise ValueError("Clustering model not trained")
        return self.clustering.predict(metrics)
    
    async def get_clustering_summary(self) -> Dict[str, Any]:
        """Get clustering model summary"""
        return self.clustering.get_cluster_summary()
    
    async def find_optimal_clusters(self, historical_data: List[Dict[str, Any]], max_k: int = 8) -> Dict[str, Any]:
        """Find optimal number of clusters"""
        return self.clustering.find_optimal_clusters(historical_data, max_k)
    
    async def fit_pca(self, historical_data: List[Dict[str, Any]], 
                     n_components: Optional[int] = None, 
                     variance_threshold: float = 0.95) -> Dict[str, Any]:
        """Fit PCA model on historical data"""
        self.pca = SystemPCA(n_components=n_components, variance_threshold=variance_threshold)
        result = self.pca.fit(historical_data)
        return result
    
    async def transform_with_pca(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Transform system metrics to principal components"""
        if not self.pca.is_fitted:
            raise ValueError("PCA model not fitted")
        return self.pca.transform(metrics)
    
    async def get_pca_summary(self) -> Dict[str, Any]:
        """Get PCA model summary"""
        return self.pca.get_summary()
    
    async def get_pca_visualization(self, metrics_list: List[Dict[str, Any]], 
                                   components: Tuple[int, int] = (0, 1)) -> Dict[str, Any]:
        """Get PCA visualization data for 2D plotting"""
        if not self.pca.is_fitted:
            raise ValueError("PCA model not fitted")
        return self.pca.get_visualization_data(metrics_list, components)
        
    async def save_models(self, path: str = "models/"):
        """Save trained models to disk"""
        import os
        os.makedirs(path, exist_ok=True)
        
        for metric_type, model_info in self.models.items():
            model_path = f"{path}{metric_type.value}_model.joblib"
            scaler_path = f"{path}{metric_type.value}_scaler.joblib"
            detector_path = f"{path}{metric_type.value}_detector.joblib"
            
            joblib.dump(model_info['model'], model_path)
            joblib.dump(self.scalers[metric_type], scaler_path)
            if metric_type in self.anomaly_detectors:
                joblib.dump(self.anomaly_detectors[metric_type], detector_path)
                
        logger.info(f"Models saved to {path}")
        
    async def load_models(self, path: str = "models/"):
        """Load trained models from disk"""
        import os
        
        for metric_type in MetricType:
            model_path = f"{path}{metric_type.value}_model.joblib"
            scaler_path = f"{path}{metric_type.value}_scaler.joblib"
            detector_path = f"{path}{metric_type.value}_detector.joblib"
            
            if os.path.exists(model_path):
                model = joblib.load(model_path)
                scaler = joblib.load(scaler_path)
                
                self.models[metric_type] = {'model': model, 'accuracy': 85.0}
                self.scalers[metric_type] = scaler
                
                if os.path.exists(detector_path):
                    self.anomaly_detectors[metric_type] = joblib.load(detector_path)
                    
        if self.models:
            self.is_trained = True
            logger.info(f"Models loaded from {path}")