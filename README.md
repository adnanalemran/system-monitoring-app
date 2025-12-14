# Smart System Monitor & Analytics Platform

A comprehensive system monitoring platform that combines Operating Systems monitoring with Machine Learning analytics, built with Python, FastAPI, and eBPF.

![System Dashboard](docs/dashboard.png)
![Anomaly Detection](docs/anamaly_detection.png)

## Features

### Operating Systems Components
- **Real-time System Monitoring**: CPU, memory, disk, and network metrics
- **eBPF Integration**: Deep kernel-level monitoring and event tracing
- **Process Monitoring**: Track running processes and their resource usage
- **System Information**: Detailed system specs and configuration

### Data Mining/ML Components
- **Performance Prediction**: ML models to predict system performance trends
- **Anomaly Detection**: Identify unusual system behavior patterns
- **Time Series Analysis**: Historical data analysis with trend detection
- **Performance Analytics**: Comprehensive system performance insights
- **K-Means Clustering**: Cluster system performance states (Idle, Moderate, High Load)
- **PCA (Principal Component Analysis)**: Dimensionality reduction for system metrics visualization

### Additional Features
- **RESTful API**: Complete API for system monitoring and analytics
- **Real-time Data Pipeline**: Process and analyze metrics in real-time
- **Data Export**: Export data in JSON/CSV formats
- **Docker Support**: Containerized deployment
- **Grafana Integration**: Visualization dashboards

## Installation

### Prerequisites
- Python 3.11+
- Linux system (for eBPF features)
- Root privileges (for eBPF monitoring)

### Local Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd data-mining-os-project
   ```

2. **Create virtual environment**:
   ```bash
   python3 -m venv ~/venv
   source ~/venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your preferred settings
   ```

5. **Run the application**:
   ```bash
   python main.py
   ```

### Docker Setup

1. **Using Docker Compose** (Recommended):
   ```bash
   docker-compose up -d
   ```

2. **Building manually**:
   ```bash
   docker build -t system-monitor .
   docker run -p 8000:8000 system-monitor
   ```

## API Documentation

Once running, visit:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### Key Endpoints

#### System Monitoring
- `GET /api/v1/metrics/current` - Current system metrics
- `GET /api/v1/metrics/history` - Historical metrics
- `GET /api/v1/processes/top` - Top processes by resource usage
- `GET /api/v1/system/info` - System information

#### Machine Learning
- `POST /api/v1/predict` - Predict system performance
- `GET /api/v1/analytics/anomalies` - Detect anomalies
- `GET /api/v1/analytics/performance` - Performance analytics

#### Clustering (K-Means)
- `POST /api/v1/clustering/train` - Train clustering model
- `GET /api/v1/clustering/predict` - Predict cluster for current metrics
- `GET /api/v1/clustering/summary` - Get clustering model summary
- `GET /api/v1/clustering/optimal` - Find optimal number of clusters

#### Dimensionality Reduction (PCA)
- `POST /api/v1/pca/fit` - Fit PCA model on historical data
- `GET /api/v1/pca/transform` - Transform metrics to principal components
- `GET /api/v1/pca/summary` - Get PCA model summary
- `GET /api/v1/pca/visualization` - Get 2D visualization data

#### eBPF Monitoring
- `GET /api/v1/ebpf/events` - eBPF kernel events

## Project Structure

```
data-mining-os-project/
├── main.py                 # FastAPI application entry point
├── requirements.txt        # Python dependencies
├── Dockerfile             # Container configuration
├── docker-compose.yml     # Multi-service deployment
├── .env.example           # Environment configuration template
└── src/
    ├── api/               # API routes and models
    │   ├── routes.py      # FastAPI routes
    │   └── models.py      # Pydantic models
    ├── monitoring/        # System monitoring
    │   ├── system_monitor.py  # Main monitoring logic
    │   └── ebpf_monitor.py    # eBPF integration
    ├── ml/                # Machine learning
    │   └── predictor.py   # ML models and predictions
    ├── data/              # Data processing
    │   └── pipeline.py    # Real-time data pipeline
    ├── utils/             # Utilities
    │   └── helpers.py     # Helper functions
    └── config.py          # Configuration management
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 8000 | Server port |
| `DEBUG` | true | Debug mode |
| `MONITORING_INTERVAL` | 5 | Monitoring interval (seconds) |
| `DATA_RETENTION_DAYS` | 30 | Data retention period |
| `ENABLE_EBPF` | true | Enable eBPF monitoring |
| `MODEL_UPDATE_INTERVAL` | 3600 | ML model update interval |

### eBPF Requirements

For eBPF functionality:
- Linux kernel 4.1+
- BCC tools installed
- Root privileges
- Kernel headers

To install BCC on Ubuntu:
```bash
sudo apt-get install bpfcc-tools linux-headers-$(uname -r)
```

## Usage Examples

### Get Current System Metrics
```bash
curl http://localhost:8000/api/v1/metrics/current
```

### Predict CPU Usage
```bash
curl -X POST http://localhost:8000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "metric_type": "cpu",
    "prediction_horizon": 300,
    "include_confidence": true
  }'
```

### Get Performance Analytics
```bash
curl http://localhost:8000/api/v1/analytics/performance?hours=24
```

## Machine Learning Models

### Prediction Models
- **Random Forest Regressor**: For time series prediction
- **Feature Engineering**: Time-based features, rolling statistics, lag features
- **Metrics Supported**: CPU, memory, disk usage, network traffic

### Anomaly Detection
- **Isolation Forest**: Unsupervised anomaly detection
- **Real-time Detection**: Continuous monitoring for unusual patterns
- **Severity Scoring**: Categorized anomaly severity levels

### Clustering Analysis
- **K-Means Clustering**: Group system performance states into clusters
- **Cluster Analysis**: Identify idle, moderate, and high-load states
- **Optimal Cluster Selection**: Automatic determination of optimal number of clusters
- **Silhouette Score**: Evaluate clustering quality

### Dimensionality Reduction
- **Principal Component Analysis (PCA)**: Reduce system metrics dimensionality
- **Variance Retention**: Configurable variance threshold (default 95%)
- **Feature Importance**: Understand which metrics contribute most to variance
- **2D Visualization**: Project high-dimensional data for visualization

### Data Pipeline
- **Real-time Processing**: Continuous data ingestion and processing
- **Feature Engineering**: Automated feature creation
- **Data Aggregation**: Hourly, daily, and real-time statistics
- **Quality Monitoring**: Data quality metrics and validation

## Performance Considerations

- **Memory Usage**: Circular buffers limit memory usage
- **CPU Efficiency**: Asynchronous processing for non-blocking operations
- **Data Retention**: Configurable retention policies
- **Scalability**: Modular design for horizontal scaling

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Troubleshooting

### Common Issues

1. **eBPF Permission Denied**:
   - Run with sudo or disable eBPF: `ENABLE_EBPF=false`

2. **Missing Dependencies**:
   - Install BCC tools: `sudo apt-get install bpfcc-tools`

3. **Port Already in Use**:
   - Change port in environment: `PORT=8001`

### Logs

Check application logs:
- Local: `system_monitor.log`
- Docker: `docker-compose logs system-monitor`

## Academic Context

This project demonstrates:

### Operating Systems Concepts
- System call monitoring via eBPF
- Process and resource management
- Kernel-level event tracing
- System performance metrics

### Data Mining/ML Concepts
- Time series analysis and prediction
- Anomaly detection algorithms
- Feature engineering techniques
- Real-time data processing pipelines
- Performance analytics and insights
- **K-Means Clustering**: Unsupervised learning for system state classification
- **Principal Component Analysis (PCA)**: Dimensionality reduction and feature extraction

Perfect for CSE students studying both Operating Systems and Data Mining/Machine Learning courses.