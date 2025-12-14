"""Clustering analysis for system performance states using k-Means"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score
import logging

logger = logging.getLogger(__name__)

class SystemClustering:
    """K-Means clustering for system performance states"""
    
    def __init__(self, n_clusters: int = 3):
        """
        Initialize clustering model
        
        Args:
            n_clusters: Number of clusters (default: 3 for idle, moderate, high load)
        """
        self.n_clusters = n_clusters
        self.kmeans = None
        self.scaler = StandardScaler()
        self.feature_columns = [
            'cpu_percent', 
            'memory_percent', 
            'disk_usage_percent',
            'network_bytes_sent',
            'network_bytes_recv',
            'active_processes'
        ]
        self.cluster_labels = None
        self.cluster_centers = None
        self.is_trained = False
        self.silhouette_score = None
        self.davies_bouldin_score = None
        self.cluster_names = {
            0: "Idle",
            1: "Moderate",
            2: "High Load"
        }
        
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare features for clustering
        
        Args:
            df: DataFrame with system metrics
            
        Returns:
            DataFrame with prepared features
        """
        df = df.copy()
        
        # Select and normalize features
        feature_cols = [col for col in self.feature_columns if col in df.columns]
        
        # Handle missing values
        df[feature_cols] = df[feature_cols].fillna(0)
        
        # Normalize network bytes (they can be very large)
        if 'network_bytes_sent' in df.columns:
            df['network_bytes_sent'] = df['network_bytes_sent'] / (1024**2)  # Convert to MB
        if 'network_bytes_recv' in df.columns:
            df['network_bytes_recv'] = df['network_bytes_recv'] / (1024**2)  # Convert to MB
            
        return df[feature_cols]
    
    def fit(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Train k-Means clustering model on historical data
        
        Args:
            historical_data: List of system metrics dictionaries
            
        Returns:
            Dictionary with training results
        """
        if not historical_data or len(historical_data) < self.n_clusters:
            logger.warning(f"Insufficient data for clustering. Need at least {self.n_clusters} samples.")
            return {"status": "insufficient_data"}
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(historical_data)
            
            # Prepare features
            features = self.prepare_features(df)
            
            if len(features) < self.n_clusters:
                logger.warning(f"Not enough samples for {self.n_clusters} clusters")
                return {"status": "insufficient_samples"}
            
            # Scale features
            features_scaled = self.scaler.fit_transform(features)
            
            # Train k-Means
            self.kmeans = KMeans(
                n_clusters=self.n_clusters,
                random_state=42,
                n_init=10,
                max_iter=300
            )
            self.cluster_labels = self.kmeans.fit_predict(features_scaled)
            self.cluster_centers = self.kmeans.cluster_centers_
            
            # Calculate evaluation metrics
            self.silhouette_score = silhouette_score(features_scaled, self.cluster_labels)
            self.davies_bouldin_score = davies_bouldin_score(features_scaled, self.cluster_labels)
            
            self.is_trained = True
            
            # Analyze clusters
            cluster_analysis = self._analyze_clusters(df, features)
            
            logger.info(f"K-Means clustering trained successfully. Silhouette score: {self.silhouette_score:.4f}")
            
            return {
                "status": "success",
                "n_clusters": self.n_clusters,
                "n_samples": len(features),
                "silhouette_score": float(self.silhouette_score),
                "davies_bouldin_score": float(self.davies_bouldin_score),
                "cluster_analysis": cluster_analysis
            }
            
        except Exception as e:
            logger.error(f"Error training clustering model: {e}")
            return {"status": "error", "message": str(e)}
    
    def _analyze_clusters(self, df: pd.DataFrame, features: pd.DataFrame) -> Dict[str, Any]:
        """Analyze cluster characteristics"""
        cluster_stats = {}
        
        for cluster_id in range(self.n_clusters):
            cluster_mask = self.cluster_labels == cluster_id
            cluster_data = features[cluster_mask]
            
            if len(cluster_data) > 0:
                cluster_stats[cluster_id] = {
                    "cluster_name": self.cluster_names.get(cluster_id, f"Cluster {cluster_id}"),
                    "size": int(cluster_mask.sum()),
                    "percentage": float((cluster_mask.sum() / len(features)) * 100),
                    "centroid": self.cluster_centers[cluster_id].tolist(),
                    "mean_values": cluster_data.mean().to_dict(),
                    "std_values": cluster_data.std().to_dict()
                }
        
        return cluster_stats
    
    def predict(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict cluster for a single system metric
        
        Args:
            metrics: Dictionary with system metrics
            
        Returns:
            Dictionary with cluster prediction
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame([metrics])
            
            # Prepare features
            features = self.prepare_features(df)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Predict cluster
            cluster_id = self.kmeans.predict(features_scaled)[0]
            distance_to_centroid = np.linalg.norm(
                features_scaled[0] - self.cluster_centers[cluster_id]
            )
            
            return {
                "cluster_id": int(cluster_id),
                "cluster_name": self.cluster_names.get(cluster_id, f"Cluster {cluster_id}"),
                "distance_to_centroid": float(distance_to_centroid),
                "confidence": float(1 / (1 + distance_to_centroid))  # Higher distance = lower confidence
            }
            
        except Exception as e:
            logger.error(f"Error predicting cluster: {e}")
            raise
    
    def predict_batch(self, metrics_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Predict clusters for multiple system metrics
        
        Args:
            metrics_list: List of system metrics dictionaries
            
        Returns:
            List of cluster predictions
        """
        if not self.is_trained:
            raise ValueError("Model not trained. Call fit() first.")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(metrics_list)
            
            # Prepare features
            features = self.prepare_features(df)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Predict clusters
            cluster_ids = self.kmeans.predict(features_scaled)
            distances = [
                np.linalg.norm(features_scaled[i] - self.cluster_centers[cluster_ids[i]])
                for i in range(len(features_scaled))
            ]
            
            results = []
            for i, cluster_id in enumerate(cluster_ids):
                results.append({
                    "cluster_id": int(cluster_id),
                    "cluster_name": self.cluster_names.get(cluster_id, f"Cluster {cluster_id}"),
                    "distance_to_centroid": float(distances[i]),
                    "confidence": float(1 / (1 + distances[i]))
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Error predicting clusters in batch: {e}")
            raise
    
    def get_cluster_summary(self) -> Dict[str, Any]:
        """Get summary of all clusters"""
        if not self.is_trained:
            return {"status": "not_trained"}
        
        return {
            "n_clusters": self.n_clusters,
            "silhouette_score": float(self.silhouette_score) if self.silhouette_score else None,
            "davies_bouldin_score": float(self.davies_bouldin_score) if self.davies_bouldin_score else None,
            "cluster_centers": self.cluster_centers.tolist() if self.cluster_centers is not None else None,
            "cluster_names": self.cluster_names
        }
    
    def find_optimal_clusters(self, historical_data: List[Dict[str, Any]], max_k: int = 8) -> Dict[str, Any]:
        """
        Find optimal number of clusters using elbow method and silhouette score
        
        Args:
            historical_data: List of system metrics dictionaries
            max_k: Maximum number of clusters to test
            
        Returns:
            Dictionary with optimal k and evaluation metrics
        """
        if not historical_data:
            return {"status": "insufficient_data"}
        
        try:
            df = pd.DataFrame(historical_data)
            features = self.prepare_features(df)
            features_scaled = self.scaler.fit_transform(features)
            
            if len(features_scaled) < max_k:
                max_k = len(features_scaled)
            
            k_range = range(2, min(max_k + 1, len(features_scaled)))
            inertias = []
            silhouette_scores = []
            
            for k in k_range:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                labels = kmeans.fit_predict(features_scaled)
                inertias.append(kmeans.inertia_)
                silhouette_scores.append(silhouette_score(features_scaled, labels))
            
            # Find optimal k (highest silhouette score)
            optimal_k = k_range[np.argmax(silhouette_scores)]
            
            return {
                "optimal_k": int(optimal_k),
                "k_range": [int(k) for k in k_range],
                "inertias": [float(i) for i in inertias],
                "silhouette_scores": [float(s) for s in silhouette_scores],
                "best_silhouette_score": float(max(silhouette_scores))
            }
            
        except Exception as e:
            logger.error(f"Error finding optimal clusters: {e}")
            return {"status": "error", "message": str(e)}

