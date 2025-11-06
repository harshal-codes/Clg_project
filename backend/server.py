from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import joblib
import pandas as pd
import numpy as np
from io import StringIO

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'netra-x-super-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Load ML models
try:
    ml_artifacts = joblib.load(ROOT_DIR / 'ml_models.pkl')
    rf_model = ml_artifacts['rf_model']
    xgb_model = ml_artifacts['xgb_model']
    label_encoders = ml_artifacts['label_encoders']
    y_encoder = ml_artifacts['y_encoder']
    feature_names = ml_artifacts['feature_names']
    print("✅ ML models loaded successfully")
except Exception as e:
    print(f"⚠️ ML models not found: {e}")
    rf_model = None
    xgb_model = None

# Create the main app
app = FastAPI(title="Netra-X API", version="1.0.0")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# ==================== Models ====================

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

class LogEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime
    source_ip: str
    dest_ip: str
    protocol: str
    action: str
    threat_label: str
    log_type: str
    bytes_transferred: int
    user_agent: str
    request_path: str
    ml_prediction: Optional[str] = None
    rf_prediction: Optional[str] = None
    xgb_prediction: Optional[str] = None
    confidence: Optional[float] = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ThreatAlert(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    log_id: str
    threat_type: str
    severity: str  # high, medium, low
    source_ip: str
    dest_ip: str
    description: str
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "active"  # active, resolved, false_positive
    analyst_feedback: Optional[str] = None
    analyst_comment: Optional[str] = None

class AlertFeedback(BaseModel):
    feedback: str  # true_positive, false_positive, true_negative, false_negative
    comment: Optional[str] = None

class LogReview(BaseModel):
    classification: str  # threat, normal
    comment: Optional[str] = None

class ChatMessage(BaseModel):
    message: str
    context: Optional[str] = "general"  # general, ddos, system

class DashboardStats(BaseModel):
    total_logs: int
    total_threats: int
    benign_count: int
    suspicious_count: int
    malicious_count: int
    active_alerts: int
    top_threat_sources: List[Dict[str, Any]]
    threat_timeline: List[Dict[str, Any]]

# ==================== Helper Functions ====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, email: str) -> str:
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user = await db.users.find_one({"id": payload['user_id']}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def extract_features_for_prediction(log_data: dict) -> pd.DataFrame:
    """Extract features from log data for ML prediction"""
    df = pd.DataFrame([log_data])
    
    # Parse timestamp
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['day_of_month'] = df['timestamp'].dt.day
    df['month'] = df['timestamp'].dt.month
    
    # IP features
    df['source_is_private'] = df['source_ip'].str.startswith('192.168').astype(int)
    df['dest_is_private'] = df['dest_ip'].str.startswith('192.168').astype(int)
    
    # Encode categorical variables
    for col in ['protocol', 'action', 'log_type', 'user_agent', 'request_path']:
        if col in label_encoders:
            try:
                df[f'{col}_encoded'] = label_encoders[col].transform(df[col].astype(str))
            except:
                df[f'{col}_encoded'] = 0
    
    return df[feature_names]

# ==================== Auth Routes ====================

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = {
        "id": str(uuid.uuid4()),
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user)
    
    token = create_token(user['id'], user['email'])
    
    return {
        "token": token,
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name']
        }
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user['id'], user['email'])
    
    return {
        "token": token,
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name']
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

# ==================== Log Analysis Routes ====================

@api_router.post("/logs/upload")
async def upload_logs(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload and analyze a CSV file of logs"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    content = await file.read()
    df = pd.read_csv(StringIO(content.decode('utf-8')))
    
    # Validate required columns
    required_cols = ['timestamp', 'source_ip', 'dest_ip', 'protocol', 'action', 
                     'log_type', 'bytes_transferred', 'user_agent', 'request_path']
    
    if not all(col in df.columns for col in required_cols):
        raise HTTPException(status_code=400, detail=f"CSV must contain: {', '.join(required_cols)}")
    
    logs_inserted = []
    alerts_created = []
    
    for _, row in df.iterrows():
        log_dict = row.to_dict()
        
        # ML Prediction
        if rf_model and xgb_model:
            features = extract_features_for_prediction(log_dict)
            rf_pred = rf_model.predict(features)[0]
            xgb_pred = xgb_model.predict(features)[0]
            rf_proba = rf_model.predict_proba(features)[0]
            xgb_proba = xgb_model.predict_proba(features)[0]
            
            # Ensemble: use XGBoost if both agree, otherwise use higher confidence
            if rf_pred == xgb_pred:
                final_pred = rf_pred
                confidence = (rf_proba.max() + xgb_proba.max()) / 2
            else:
                if rf_proba.max() > xgb_proba.max():
                    final_pred = rf_pred
                    confidence = rf_proba.max()
                else:
                    final_pred = xgb_pred
                    confidence = xgb_proba.max()
            
            log_dict['ml_prediction'] = y_encoder.inverse_transform([final_pred])[0]
            log_dict['rf_prediction'] = y_encoder.inverse_transform([rf_pred])[0]
            log_dict['xgb_prediction'] = y_encoder.inverse_transform([xgb_pred])[0]
            log_dict['confidence'] = float(confidence)
        
        # Create log entry
        log_entry = {
            "id": str(uuid.uuid4()),
            "timestamp": log_dict['timestamp'],
            "source_ip": log_dict['source_ip'],
            "dest_ip": log_dict['dest_ip'],
            "protocol": log_dict['protocol'],
            "action": log_dict['action'],
            "threat_label": log_dict.get('threat_label', 'unknown'),
            "log_type": log_dict['log_type'],
            "bytes_transferred": int(log_dict['bytes_transferred']),
            "user_agent": log_dict['user_agent'],
            "request_path": log_dict['request_path'],
            "ml_prediction": log_dict.get('ml_prediction'),
            "rf_prediction": log_dict.get('rf_prediction'),
            "xgb_prediction": log_dict.get('xgb_prediction'),
            "confidence": log_dict.get('confidence'),
            "uploaded_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.logs.insert_one(log_entry)
        logs_inserted.append(log_entry['id'])
        
        # Create alert if threat detected
        if log_dict.get('ml_prediction') in ['malicious', 'suspicious']:
            severity = 'high' if log_dict['ml_prediction'] == 'malicious' else 'medium'
            alert = {
                "id": str(uuid.uuid4()),
                "log_id": log_entry['id'],
                "threat_type": log_dict['ml_prediction'],
                "severity": severity,
                "source_ip": log_dict['source_ip'],
                "dest_ip": log_dict['dest_ip'],
                "description": f"{log_dict['ml_prediction'].title()} activity detected from {log_dict['source_ip']}",
                "detected_at": datetime.now(timezone.utc).isoformat(),
                "status": "active"
            }
            await db.alerts.insert_one(alert)
            alerts_created.append(alert['id'])
    
    return {
        "logs_processed": len(logs_inserted),
        "alerts_created": len(alerts_created),
        "log_ids": logs_inserted[:10]  # Return first 10
    }

@api_router.get("/logs")
async def get_logs(
    limit: int = 100,
    threat_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get logs with optional filtering"""
    query = {}
    if threat_type:
        query['ml_prediction'] = threat_type
    
    logs = await db.logs.find(query, {"_id": 0}).sort("uploaded_at", -1).limit(limit).to_list(limit)
    return logs

@api_router.get("/logs/{log_id}")
async def get_log(log_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific log entry"""
    log = await db.logs.find_one({"id": log_id}, {"_id": 0})
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    return log

# ==================== Alert Routes ====================

@api_router.get("/alerts")
async def get_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100,
    current_user: dict = Depends(get_current_user)
):
    """Get alerts with optional filtering"""
    query = {}
    if status:
        query['status'] = status
    if severity:
        query['severity'] = severity
    
    alerts = await db.alerts.find(query, {"_id": 0}).sort("detected_at", -1).limit(limit).to_list(limit)
    return alerts

@api_router.put("/alerts/{alert_id}/feedback")
async def update_alert_feedback(
    alert_id: str,
    feedback: AlertFeedback,
    current_user: dict = Depends(get_current_user)
):
    """Update alert with analyst feedback"""
    alert = await db.alerts.find_one({"id": alert_id})
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    update_data = {
        "analyst_feedback": feedback.feedback,
        "analyst_comment": feedback.comment,
        "status": "resolved" if feedback.feedback in ['false_positive', 'true_positive'] else "active"
    }
    
    await db.alerts.update_one({"id": alert_id}, {"$set": update_data})
    
    return {"message": "Feedback recorded successfully"}

# ==================== Dashboard Routes ====================

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    """Get dashboard statistics"""
    
    # Count total logs
    total_logs = await db.logs.count_documents({})
    
    # Count by threat type
    benign_count = await db.logs.count_documents({"ml_prediction": "benign"})
    suspicious_count = await db.logs.count_documents({"ml_prediction": "suspicious"})
    malicious_count = await db.logs.count_documents({"ml_prediction": "malicious"})
    
    # Active alerts
    active_alerts = await db.alerts.count_documents({"status": "active"})
    
    # Top threat sources
    threat_logs = await db.logs.find({
        "ml_prediction": {"$in": ["suspicious", "malicious"]}
    }, {"_id": 0, "source_ip": 1, "ml_prediction": 1}).to_list(1000)
    
    ip_counts = {}
    for log in threat_logs:
        ip = log['source_ip']
        ip_counts[ip] = ip_counts.get(ip, 0) + 1
    
    top_sources = [
        {"ip": ip, "count": count}
        for ip, count in sorted(ip_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    
    # Threat timeline (last 24 hours by hour)
    recent_logs = await db.logs.find({}, {"_id": 0, "timestamp": 1, "ml_prediction": 1}).to_list(10000)
    
    timeline = []
    if recent_logs:
        df = pd.DataFrame(recent_logs)
        if len(df) > 0:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['hour'] = df['timestamp'].dt.floor('H')
            grouped = df.groupby(['hour', 'ml_prediction']).size().reset_index(name='count')
            for _, row in grouped.iterrows():
                timeline.append({
                    "timestamp": row['hour'].isoformat(),
                    "threat_type": row['ml_prediction'],
                    "count": int(row['count'])
                })
    
    return {
        "total_logs": total_logs,
        "total_threats": suspicious_count + malicious_count,
        "benign_count": benign_count,
        "suspicious_count": suspicious_count,
        "malicious_count": malicious_count,
        "active_alerts": active_alerts,
        "top_threat_sources": top_sources,
        "threat_timeline": timeline
    }

@api_router.get("/dashboard/network-activity")
async def get_network_activity(current_user: dict = Depends(get_current_user)):
    """Get network activity for visualization"""
    logs = await db.logs.find({}, {
        "_id": 0,
        "source_ip": 1,
        "dest_ip": 1,
        "ml_prediction": 1,
        "confidence": 1,
        "bytes_transferred": 1,
        "protocol": 1
    }).limit(500).to_list(500)
    
    return {"network_activity": logs}

# ==================== Health Check ====================

@api_router.get("/")
async def root():
    return {
        "message": "Netra-X API",
        "version": "1.0.0",
        "ml_models_loaded": rf_model is not None and xgb_model is not None
    }

@api_router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "ml_models": "loaded" if rf_model and xgb_model else "not loaded",
        "database": "connected"
    }

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
