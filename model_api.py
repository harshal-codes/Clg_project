import os
import time
import logging
import joblib
import pandas as pd
import numpy as np
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram, Gauge
import uvicorn
from datetime import datetime
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("api.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Threat Detection API",
             description="API for detecting cybersecurity threats",
             version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics
REQUEST_COUNT = Counter(
    'request_count', 'App Request Count',
    ['method', 'endpoint', 'http_status']
)
REQUEST_LATENCY = Histogram(
    'request_latency_seconds', 'Request latency in seconds',
    ['endpoint']
)
PREDICTION_SCORE = Gauge(
    'prediction_score', 'Prediction score distribution',
    ['model_name', 'prediction_class']
)
DATA_DRIFT = Gauge(
    'data_drift_score', 'Data drift detection score',
    ['feature']
)

# Model and vectorizer paths
MODEL_PATH = "random_forest_model.joblib"
VECTORIZER_PATH = "tfidf_vectorizer.joblib"
ENCODER_PATHS = {
    'category': 'Category_encoder.joblib',
    'target_type': 'Target Type_encoder.joblib'
}

# Load models and encoders
try:
    model = joblib.load(MODEL_PATH)
    vectorizer = joblib.load(VECTORIZER_PATH)
    encoders = {name: joblib.load(path) for name, path in ENCODER_PATHS.items()}
    logger.info("Successfully loaded models and encoders")
except Exception as e:
    logger.error(f"Error loading models: {str(e)}")
    raise

# Request models
class ThreatInput(BaseModel):
    description: str
    steps: str
    category: str
    target_type: str
    tools: str = ""

class BatchPredictionInput(BaseModel):
    data: List[ThreatInput]

# Helper functions
def preprocess_input(data: ThreatInput) -> pd.DataFrame:
    """Preprocess input data for prediction"""
    # Create features
    features = {
        'description': data.description,
        'steps': data.steps,
        'desc_length': len(data.description),
        'steps_length': len(data.steps),
        'num_tools': len(data.tools.split(',')) if data.tools else 0,
        'category': data.category,
        'target_type': data.target_type
    }
    
    # Convert to DataFrame
    df = pd.DataFrame([features])
    
    # Encode categorical variables
    for col, encoder in encoders.items():
        if col in df.columns:
            df[col + '_encoded'] = encoder.transform(df[col])
    
    # Vectorize text
    desc_tfidf = vectorizer.transform(df['description'])
    steps_tfidf = vectorizer.transform(df['steps'])
    
    # Combine all features
    X = np.hstack([
        desc_tfidf.toarray(),
        steps_tfidf.toarray(),
        df[['desc_length', 'steps_length', 'num_tools', 'category_encoded', 'Target Type_encoded']].values
    ])
    
    return X

def detect_data_drift(X: np.ndarray) -> Dict[str, float]:
    """Detect data drift for monitoring"""
    # In a real-world scenario, compare with training data statistics
    # This is a simplified version
    drift_scores = {}
    for i in range(X.shape[1]):
        # Simple drift detection based on feature value ranges
        min_val = X[:, i].min()
        max_val = X[:, i].max()
        drift_scores[f'feature_{i}'] = float(max_val - min_val)  # Simplified drift score
        
        # Update Prometheus metrics
        DATA_DRIFT.labels(feature=f'feature_{i}').set(drift_scores[f'feature_{i}'])
    
    return drift_scores

# Middleware for request monitoring
@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    # Log request
    REQUEST_LATENCY.labels(endpoint=request.url.path).observe(process_time)
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        http_status=response.status_code
    ).inc()
    
    return response

# API endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.post("/predict")
async def predict(threat: ThreatInput):
    """Make a single prediction"""
    try:
        # Preprocess input
        X = preprocess_input(threat)
        
        # Make prediction
        prediction = model.predict(X)[0]
        proba = model.predict_proba(X)[0].max()
        
        # Log prediction
        PREDICTION_SCORE.labels(
            model_name='random_forest',
            prediction_class=str(prediction)
        ).set(proba)
        
        # Check for data drift
        drift_scores = detect_data_drift(X)
        
        return {
            "prediction": int(prediction),
            "confidence": float(proba),
            "drift_scores": drift_scores,
            "model_version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict_batch")
async def predict_batch(batch: BatchPredictionInput):
    """Make batch predictions"""
    try:
        results = []
        for item in batch.data:
            X = preprocess_input(item)
            prediction = model.predict(X)[0]
            proba = model.predict_proba(X)[0].max()
            results.append({
                "prediction": int(prediction),
                "confidence": float(proba)
            })
        return {"predictions": results}
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/model/info")
async def model_info():
    """Get model information"""
    return {
        "model_type": type(model).__name__,
        "model_params": model.get_params(),
        "training_date": datetime.fromtimestamp(os.path.getmtime(MODEL_PATH)).isoformat(),
        "feature_count": model.n_features_in_ if hasattr(model, 'n_features_in_') else "Unknown"
    }

# Initialize Prometheus instrumentation
instrumentator = Instrumentator()
# Instrument the app with default metrics
instrumentator.instrument(app).expose(app, include_in_schema=False)

# Add custom metrics
REQUEST_COUNT = Counter(
    'request_count', 'App Request Count',
    ['method', 'endpoint', 'http_status']
)
REQUEST_LATENCY = Histogram(
    'request_latency_seconds', 'Request latency in seconds',
    ['endpoint']
)
PREDICTION_SCORE = Gauge(
    'prediction_score', 'Prediction score distribution',
    ['model_name', 'prediction_class']
)
DATA_DRIFT = Gauge(
    'data_drift_score', 'Data drift detection score',
    ['feature']
)

if __name__ == "__main__":
    uvicorn.run("model_api:app", host="0.0.0.0", port=8000, reload=True)
