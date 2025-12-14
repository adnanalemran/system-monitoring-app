# Clustering and PCA Features Documentation

## Overview

This document describes the newly added **K-Means Clustering** and **Principal Component Analysis (PCA)** features to the System Monitoring Platform, which enhance the project's alignment with the Data Mining course syllabus.

---

## K-Means Clustering

### Purpose
Cluster system performance states into distinct groups (e.g., Idle, Moderate Load, High Load) to identify patterns in system behavior.

### Implementation
**File**: `src/ml/clustering.py`

### Key Features
- **K-Means Algorithm**: Unsupervised clustering of system metrics
- **Automatic Cluster Naming**: Idle, Moderate, High Load states
- **Evaluation Metrics**: Silhouette score and Davies-Bouldin score
- **Optimal Cluster Selection**: Elbow method to find best number of clusters
- **Real-time Prediction**: Classify current system state

### API Endpoints

#### 1. Train Clustering Model
```http
POST /api/v1/clustering/train
Content-Type: application/json

{
  "n_clusters": 3,
  "hours": 24
}
```

**Response:**
```json
{
  "status": "success",
  "n_clusters": 3,
  "n_samples": 17280,
  "silhouette_score": 0.75,
  "davies_bouldin_score": 0.45,
  "cluster_analysis": {
    "0": {
      "cluster_name": "Idle",
      "size": 12000,
      "percentage": 69.4,
      "mean_values": {
        "cpu_percent": 15.2,
        "memory_percent": 35.8,
        ...
      }
    },
    ...
  },
  "current_cluster": {
    "cluster_id": 0,
    "cluster_name": "Idle",
    "distance_to_centroid": 0.23,
    "confidence": 0.81
  },
  "generated_at": "2025-01-15T10:30:00"
}
```

#### 2. Predict Cluster for Current Metrics
```http
GET /api/v1/clustering/predict
```

**Response:**
```json
{
  "prediction": {
    "cluster_id": 1,
    "cluster_name": "Moderate",
    "distance_to_centroid": 0.45,
    "confidence": 0.69
  },
  "timestamp": "2025-01-15T10:35:00"
}
```

#### 3. Get Clustering Summary
```http
GET /api/v1/clustering/summary
```

#### 4. Find Optimal Number of Clusters
```http
GET /api/v1/clustering/optimal?hours=24&max_k=8
```

**Response:**
```json
{
  "optimal_k": 3,
  "k_range": [2, 3, 4, 5, 6, 7, 8],
  "inertias": [1250.3, 890.2, 720.1, ...],
  "silhouette_scores": [0.65, 0.75, 0.68, ...],
  "best_silhouette_score": 0.75
}
```

### Usage Example

```python
from src.ml.clustering import SystemClustering

# Initialize clustering
clustering = SystemClustering(n_clusters=3)

# Train on historical data
result = clustering.fit(historical_metrics)

# Predict cluster for current system state
current_metrics = get_current_metrics()
prediction = clustering.predict(current_metrics)
print(f"System is in {prediction['cluster_name']} state")
```

---

## Principal Component Analysis (PCA)

### Purpose
Reduce the dimensionality of system metrics while retaining most of the variance, enabling visualization and efficient analysis of high-dimensional system data.

### Implementation
**File**: `src/ml/dimensionality_reduction.py`

### Key Features
- **Automatic Component Selection**: Based on variance threshold (default 95%)
- **Feature Importance**: Understand which metrics contribute most to variance
- **Inverse Transform**: Reconstruct original features from principal components
- **2D Visualization**: Project data to first 2 components for plotting
- **Variance Explanation**: See how much variance each component explains

### API Endpoints

#### 1. Fit PCA Model
```http
POST /api/v1/pca/fit
Content-Type: application/json

{
  "n_components": null,
  "variance_threshold": 0.95,
  "hours": 24
}
```

**Response:**
```json
{
  "status": "success",
  "n_components": 3,
  "n_original_features": 6,
  "total_variance_explained": 0.96,
  "variance_per_component": [0.65, 0.22, 0.09],
  "feature_importance": {
    "PC1": {
      "cpu_percent": 0.45,
      "memory_percent": 0.38,
      ...
    },
    ...
  },
  "reduction_ratio": 0.5,
  "generated_at": "2025-01-15T10:30:00"
}
```

#### 2. Transform Current Metrics
```http
GET /api/v1/pca/transform
```

**Response:**
```json
{
  "components": [2.34, -0.56, 0.12],
  "component_names": ["PC1", "PC2", "PC3"],
  "variance_explained": {
    "PC1": 0.65,
    "PC2": 0.22,
    "PC3": 0.09
  },
  "original_features": [
    "cpu_percent",
    "memory_percent",
    "disk_usage_percent",
    ...
  ]
}
```

#### 3. Get PCA Summary
```http
GET /api/v1/pca/summary
```

#### 4. Get Visualization Data
```http
GET /api/v1/pca/visualization?hours=24&pc1=0&pc2=1
```

**Response:**
```json
{
  "points": [
    {
      "x": 2.34,
      "y": -0.56,
      "pc1_name": "PC1",
      "pc2_name": "PC2"
    },
    ...
  ],
  "variance_explained": {
    "pc1": 0.65,
    "pc2": 0.22
  },
  "component_names": {
    "pc1": "PC1",
    "pc2": "PC2"
  }
}
```

### Usage Example

```python
from src.ml.dimensionality_reduction import SystemPCA

# Initialize PCA
pca = SystemPCA(n_components=None, variance_threshold=0.95)

# Fit on historical data
result = pca.fit(historical_metrics)
print(f"Reduced from {result['n_original_features']} to {result['n_components']} components")
print(f"Variance explained: {result['variance_explained']:.2%}")

# Transform current metrics
current_metrics = get_current_metrics()
transformed = pca.transform(current_metrics)
print(f"Principal components: {transformed['components']}")

# Get 2D visualization data
viz_data = pca.get_visualization_data(historical_metrics)
# Use viz_data['points'] for plotting
```

---

## Integration with Existing System

### Automatic Training
Both clustering and PCA models are automatically trained when the main predictor is initialized with historical data:

```python
# In src/ml/predictor.py
await predictor.initialize_models(historical_data)
# This now also trains clustering and PCA
```

### Access via Predictor
```python
# Clustering
cluster_result = await predictor.train_clustering(data, n_clusters=3)
current_cluster = await predictor.predict_cluster(metrics)

# PCA
pca_result = await predictor.fit_pca(data, variance_threshold=0.95)
transformed = await predictor.transform_with_pca(metrics)
```

---

## Academic Alignment

### Syllabus Topics Covered

#### ✅ Clustering Analysis (Lectures 25-29)
- **K-Means Clustering**: Implemented with configurable number of clusters
- **Cluster Evaluation**: Silhouette score and Davies-Bouldin score
- **Optimal Cluster Selection**: Elbow method implementation
- **Real-world Application**: System state classification

#### ✅ Dimensionality Reduction (Lecture 9)
- **Principal Component Analysis**: Full PCA implementation
- **Variance Threshold**: Configurable variance retention
- **Feature Importance**: Understanding component contributions
- **Visualization**: 2D projection for data exploration

### Course Outcomes (CO) Alignment

**CO1**: Apply knowledge discovery process
- ✅ Clustering demonstrates unsupervised learning
- ✅ PCA shows dimensionality reduction techniques
- ✅ Both applied to real-world system monitoring problem

**CO2**: Formulate value and application
- ✅ Clustering identifies system performance patterns
- ✅ PCA enables efficient data visualization and analysis
- ✅ Both provide insights into system behavior

**CO3**: Establish foundations for real-world contexts
- ✅ Practical implementation of clustering and PCA
- ✅ Integration with production monitoring system
- ✅ Demonstrates understanding of advanced ML concepts

---

## Testing

### Manual Testing

1. **Start the application**:
   ```bash
   python main.py
   ```

2. **Train clustering model**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/clustering/train \
     -H "Content-Type: application/json" \
     -d '{"n_clusters": 3, "hours": 24}'
   ```

3. **Predict current cluster**:
   ```bash
   curl http://localhost:8000/api/v1/clustering/predict
   ```

4. **Fit PCA model**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/pca/fit \
     -H "Content-Type: application/json" \
     -d '{"variance_threshold": 0.95, "hours": 24}'
   ```

5. **Transform metrics**:
   ```bash
   curl http://localhost:8000/api/v1/pca/transform
   ```

### Expected Results

- Clustering should identify 3 distinct system states
- Silhouette score should be > 0.5 (good clustering)
- PCA should reduce 6 features to 2-3 components while retaining >95% variance
- Visualization data should be suitable for 2D plotting

---

## Future Enhancements

1. **Additional Clustering Algorithms**:
   - DBSCAN for density-based clustering
   - Hierarchical clustering
   - k-Medoids implementation

2. **Advanced PCA Features**:
   - Incremental PCA for streaming data
   - Kernel PCA for nonlinear dimensionality reduction
   - 3D visualization support

3. **Integration**:
   - Combine clustering with anomaly detection
   - Use PCA-reduced features for prediction models
   - Real-time clustering updates

---

## References

- **Scikit-learn Documentation**: 
  - [K-Means](https://scikit-learn.org/stable/modules/clustering.html#k-means)
  - [PCA](https://scikit-learn.org/stable/modules/decomposition.html#pca)

- **Data Mining Textbook**: 
  - Han, J., Kamber, M., & Pei, J. (2022). *Data Mining: Concepts and Techniques*, 4th Edition
  - Chapter 8: Cluster Analysis
  - Chapter 2: Data Transformation and Dimensionality Reduction

