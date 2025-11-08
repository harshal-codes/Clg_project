# Threat Detection API with Monitoring

This project provides a RESTful API for detecting cybersecurity threats using machine learning models, along with comprehensive monitoring using Prometheus and Grafana.

## Features

- FastAPI-based REST API for threat detection
- Support for single and batch predictions
- Real-time monitoring with Prometheus metrics
- Beautiful Grafana dashboards for visualization
- Data drift detection
- Performance monitoring and alerting

## Prerequisites

- Python 3.8+
- Docker and Docker Compose
- pip (Python package manager)

## Installation

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd <repo-name>
   ```

2. Install Python dependencies:
   ```bash
   pip install -r api_requirements.txt
   ```

3. Make sure you have the following model files in the project root:
   - `random_forest_model.joblib`
   - `tfidf_vectorizer.joblib`
   - `Category_encoder.joblib`
   - `Target Type_encoder.joblib`

## Running the API

### Development Mode

```bash
uvicorn model_api:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### Production Mode

For production, use Gunicorn with Uvicorn workers:

```bash
gunicorn -w 4 -k uvicorn.workers.UvicornWorker model_api:app
```

## API Documentation

Once the API is running, you can access:

- Interactive API docs: `http://localhost:8000/docs`
- Alternative API docs: `http://localhost:8000/redoc`
- Prometheus metrics: `http://localhost:8000/metrics`

## Setting Up Monitoring

1. Start the monitoring stack:
   ```bash
   docker-compose -f docker-compose-monitoring.yml up -d
   ```

2. Access the monitoring tools:
   - Grafana: `http://localhost:3000` (admin/admin)
   - Prometheus: `http://localhost:9090`

3. Import the provided Grafana dashboard from `grafana/provisioning/dashboards/threat_detection_dashboard.json`

## Testing the API

Run the test script to generate sample traffic:

```bash
python test_api.py
```

For load testing:
```python
# In test_api.py, uncomment and run:
run_load_test(num_requests=1000, max_workers=20)
```

## API Endpoints

### Health Check
- `GET /health` - Check if the API is running

### Single Prediction
- `POST /predict` - Make a single prediction
  ```json
  {
    "description": "SQL injection attempt detected",
    "steps": "1. Identify form 2. Inject SQL 3. Extract data",
    "category": "Web Attack",
    "target_type": "Web Application",
    "tools": "sqlmap"
  }
  ```

### Batch Prediction
- `POST /predict_batch` - Make multiple predictions at once

### Model Information
- `GET /model/info` - Get information about the deployed model

## Monitoring and Alerts

The monitoring stack includes:

1. **Prometheus** for metrics collection
2. **Grafana** for visualization
3. **Node Exporter** for system metrics

### Key Metrics Tracked

- Request rates and latencies
- Error rates (4xx, 5xx)
- Prediction confidence scores
- Data drift detection
- System resource usage

### Setting Up Alerts

1. In Grafana, navigate to Alerting > Alert rules
2. Create a new alert rule
3. Set conditions based on metrics like:
   - High error rate: `sum(rate(request_count{http_status=~"5.."}[5m])) by (endpoint) > 5`
   - High latency: `histogram_quantile(0.95, sum(rate(request_latency_seconds_bucket[1m])) by (le, endpoint)) > 1`
   - Data drift: `data_drift_score > 0.8`

## Deployment

### Docker

Build and run the API with Docker:

```bash
docker build -t threat-detection-api .
docker run -d -p 8000:8000 threat-detection-api
```

### Kubernetes

For Kubernetes deployment, see the `kubernetes/` directory for example manifests.

## Troubleshooting

1. **Port Conflicts**: Ensure ports 8000, 9090, and 3000 are available
2. **Model Loading**: Verify all required model files are in the correct location
3. **Docker Issues**: Make sure Docker has enough resources allocated
4. **Permission Issues**: Run with appropriate permissions for file access

## License

This project is licensed under the MIT License - see the LICENSE file for details.
