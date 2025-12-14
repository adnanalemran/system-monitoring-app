"""Principal Component Analysis (PCA) for dimensionality reduction"""

import numpy as np
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger(__name__)

class SystemPCA:
    """PCA for reducing dimensionality of system metrics"""
    
    def __init__(self, n_components: Optional[int] = None, variance_threshold: float = 0.95):
        """
        Initialize PCA model
        
        Args:
            n_components: Number of components to keep (None for auto based on variance)
            variance_threshold: Minimum variance to retain (default: 0.95 = 95%)
        """
        self.n_components = n_components
        self.variance_threshold = variance_threshold
        self.pca = None
        self.scaler = StandardScaler()
        self.feature_columns = [
            'cpu_percent', 
            'memory_percent', 
            'disk_usage_percent',
            'network_bytes_sent',
            'network_bytes_recv',
            'active_processes'
        ]
        self.explained_variance_ratio_ = None
        self.components_ = None
        self.is_fitted = False
        self.original_feature_names = []
        
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare features for PCA
        
        Args:
            df: DataFrame with system metrics
            
        Returns:
            DataFrame with prepared features
        """
        df = df.copy()
        
        # Select features
        feature_cols = [col for col in self.feature_columns if col in df.columns]
        self.original_feature_names = feature_cols
        
        # Handle missing values
        df[feature_cols] = df[feature_cols].fillna(0)
        
        # Normalize network bytes
        if 'network_bytes_sent' in df.columns:
            df['network_bytes_sent'] = df['network_bytes_sent'] / (1024**2)  # Convert to MB
        if 'network_bytes_recv' in df.columns:
            df['network_bytes_recv'] = df['network_bytes_recv'] / (1024**2)  # Convert to MB
            
        return df[feature_cols]
    
    def fit(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Fit PCA model on historical data
        
        Args:
            historical_data: List of system metrics dictionaries
            
        Returns:
            Dictionary with fitting results
        """
        if not historical_data:
            logger.warning("No historical data available for PCA fitting")
            return {"status": "insufficient_data"}
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(historical_data)
            
            # Prepare features
            features = self.prepare_features(df)
            
            if len(features.columns) < 2:
                logger.warning("Not enough features for PCA")
                return {"status": "insufficient_features"}
            
            # Scale features
            features_scaled = self.scaler.fit_transform(features)
            
            # Determine number of components
            n_components = self.n_components
            if n_components is None:
                # Find number of components that explain variance_threshold variance
                temp_pca = PCA()
                temp_pca.fit(features_scaled)
                cumulative_variance = np.cumsum(temp_pca.explained_variance_ratio_)
                n_components = np.argmax(cumulative_variance >= self.variance_threshold) + 1
                n_components = min(n_components, len(features.columns))
            
            # Fit PCA
            self.pca = PCA(n_components=n_components, random_state=42)
            self.pca.fit(features_scaled)
            
            self.explained_variance_ratio_ = self.pca.explained_variance_ratio_
            self.components_ = self.pca.components_
            self.is_fitted = True
            
            # Calculate statistics
            total_variance_explained = float(np.sum(self.explained_variance_ratio_))
            reduction_ratio = float(n_components / len(features.columns))
            
            logger.info(
                f"PCA fitted successfully. "
                f"Components: {n_components}/{len(features.columns)}, "
                f"Variance explained: {total_variance_explained:.2%}"
            )
            
            return {
                "status": "success",
                "n_components": int(n_components),
                "n_original_features": int(len(features.columns)),
                "variance_explained": float(total_variance_explained),
                "variance_per_component": [float(v) for v in self.explained_variance_ratio_],
                "reduction_ratio": float(reduction_ratio),
                "feature_importance": self._get_feature_importance()
            }
            
        except Exception as e:
            logger.error(f"Error fitting PCA model: {e}")
            return {"status": "error", "message": str(e)}
    
    def _get_feature_importance(self) -> Dict[str, List[float]]:
        """Get feature importance for each principal component"""
        if not self.is_fitted or self.components_ is None:
            return {}
        
        importance = {}
        for i, component in enumerate(self.components_):
            component_name = f"PC{i+1}"
            importance[component_name] = {
                self.original_feature_names[j]: float(component[j])
                for j in range(len(self.original_feature_names))
            }
        
        return importance
    
    def transform(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform a single system metric to principal components
        
        Args:
            metrics: Dictionary with system metrics
            
        Returns:
            Dictionary with transformed components
        """
        if not self.is_fitted:
            raise ValueError("PCA not fitted. Call fit() first.")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame([metrics])
            
            # Prepare features
            features = self.prepare_features(df)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Transform to principal components
            components = self.pca.transform(features_scaled)[0]
            
            result = {
                "components": [float(c) for c in components],
                "component_names": [f"PC{i+1}" for i in range(len(components))]
            }
            
            # Add explained variance for each component
            result["variance_explained"] = {
                f"PC{i+1}": float(self.explained_variance_ratio_[i])
                for i in range(len(components))
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error transforming metrics: {e}")
            raise
    
    def transform_batch(self, metrics_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Transform multiple system metrics to principal components
        
        Args:
            metrics_list: List of system metrics dictionaries
            
        Returns:
            List of transformed components
        """
        if not self.is_fitted:
            raise ValueError("PCA not fitted. Call fit() first.")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(metrics_list)
            
            # Prepare features
            features = self.prepare_features(df)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Transform to principal components
            components = self.pca.transform(features_scaled)
            
            results = []
            for i, component_vector in enumerate(components):
                results.append({
                    "components": [float(c) for c in component_vector],
                    "component_names": [f"PC{i+1}" for i in range(len(component_vector))]
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Error transforming metrics in batch: {e}")
            raise
    
    def inverse_transform(self, components: List[float]) -> Dict[str, float]:
        """
        Transform principal components back to original feature space
        
        Args:
            components: List of principal component values
            
        Returns:
            Dictionary with reconstructed original features
        """
        if not self.is_fitted:
            raise ValueError("PCA not fitted. Call fit() first.")
        
        try:
            # Convert to numpy array
            components_array = np.array([components])
            
            # Inverse transform
            features_scaled = self.pca.inverse_transform(components_array)
            
            # Inverse scale
            features = self.scaler.inverse_transform(features_scaled)[0]
            
            # Convert back to original scale (network bytes)
            result = {}
            for i, feature_name in enumerate(self.original_feature_names):
                value = float(features[i])
                if 'network_bytes' in feature_name:
                    value = value * (1024**2)  # Convert back from MB to bytes
                result[feature_name] = value
            
            return result
            
        except Exception as e:
            logger.error(f"Error in inverse transform: {e}")
            raise
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of PCA model"""
        if not self.is_fitted:
            return {"status": "not_fitted"}
        
        return {
            "n_components": int(self.pca.n_components),
            "n_original_features": len(self.original_feature_names),
            "total_variance_explained": float(np.sum(self.explained_variance_ratio_)),
            "variance_per_component": [float(v) for v in self.explained_variance_ratio_],
            "feature_importance": self._get_feature_importance(),
            "original_features": self.original_feature_names
        }
    
    def get_visualization_data(self, metrics_list: List[Dict[str, Any]], 
                               components: Tuple[int, int] = (0, 1)) -> Dict[str, Any]:
        """
        Get data for 2D visualization (first 2 principal components)
        
        Args:
            metrics_list: List of system metrics dictionaries
            components: Tuple of component indices to use (default: first 2)
            
        Returns:
            Dictionary with visualization data
        """
        if not self.is_fitted:
            raise ValueError("PCA not fitted. Call fit() first.")
        
        try:
            transformed = self.transform_batch(metrics_list)
            
            pc1_idx, pc2_idx = components
            visualization_data = {
                "points": [
                    {
                        "x": float(t["components"][pc1_idx]),
                        "y": float(t["components"][pc2_idx]),
                        "pc1_name": t["component_names"][pc1_idx],
                        "pc2_name": t["component_names"][pc2_idx]
                    }
                    for t in transformed
                ],
                "variance_explained": {
                    "pc1": float(self.explained_variance_ratio_[pc1_idx]),
                    "pc2": float(self.explained_variance_ratio_[pc2_idx])
                },
                "component_names": {
                    "pc1": f"PC{pc1_idx+1}",
                    "pc2": f"PC{pc2_idx+1}"
                }
            }
            
            return visualization_data
            
        except Exception as e:
            logger.error(f"Error getting visualization data: {e}")
            raise

