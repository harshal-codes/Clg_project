"""
Netra-X ML Model Training Script
Trains XGBoost and Random Forest models for cybersecurity threat detection
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from imblearn.over_sampling import SMOTE
import joblib
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

def extract_features(df):
    """Feature engineering for the dataset"""
    df = df.copy()
    
    # Parse timestamp
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['day_of_month'] = df['timestamp'].dt.day
    df['month'] = df['timestamp'].dt.month
    
    # Extract IP features (private vs public)
    df['source_is_private'] = df['source_ip'].str.startswith('192.168').astype(int)
    df['dest_is_private'] = df['dest_ip'].str.startswith('192.168').astype(int)
    
    # Encode categorical variables
    label_encoders = {}
    categorical_cols = ['protocol', 'action', 'log_type', 'user_agent', 'request_path']
    
    for col in categorical_cols:
        le = LabelEncoder()
        df[f'{col}_encoded'] = le.fit_transform(df[col].astype(str))
        label_encoders[col] = le
    
    # Select features for training
    feature_cols = [
        'hour', 'day_of_week', 'day_of_month', 'month',
        'source_is_private', 'dest_is_private',
        'bytes_transferred',
        'protocol_encoded', 'action_encoded', 'log_type_encoded',
        'user_agent_encoded', 'request_path_encoded'
    ]
    
    return df[feature_cols], label_encoders

def train_models(csv_path):
    """Train XGBoost and Random Forest models"""
    print("Loading dataset...")
    df = pd.read_csv(csv_path)
    print(f"Dataset shape: {df.shape}")
    print(f"Threat distribution:\n{df['threat_label'].value_counts()}")
    
    # Feature engineering
    print("\nExtracting features...")
    X, label_encoders = extract_features(df)
    
    # Encode target variable
    y_encoder = LabelEncoder()
    y = y_encoder.fit_transform(df['threat_label'])
    
    print(f"Features shape: {X.shape}")
    print(f"Feature names: {X.columns.tolist()}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Handle imbalanced data with SMOTE
    print("\nApplying SMOTE to handle imbalanced data...")
    smote = SMOTE(random_state=42)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    print(f"After SMOTE - Training set shape: {X_train_balanced.shape}")
    
    # Train Random Forest
    print("\n" + "="*50)
    print("Training Random Forest model...")
    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train_balanced, y_train_balanced)
    
    # Evaluate Random Forest
    rf_pred = rf_model.predict(X_test)
    print("\nRandom Forest Results:")
    print(f"Accuracy: {accuracy_score(y_test, rf_pred):.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, rf_pred, target_names=y_encoder.classes_))
    
    # Train XGBoost
    print("\n" + "="*50)
    print("Training XGBoost model...")
    xgb_model = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        eval_metric='mlogloss',
        use_label_encoder=False
    )
    xgb_model.fit(X_train_balanced, y_train_balanced)
    
    # Evaluate XGBoost
    xgb_pred = xgb_model.predict(X_test)
    print("\nXGBoost Results:")
    print(f"Accuracy: {accuracy_score(y_test, xgb_pred):.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, xgb_pred, target_names=y_encoder.classes_))
    
    # Feature importance
    rf_importance = dict(zip(X.columns, rf_model.feature_importances_))
    xgb_importance = dict(zip(X.columns, xgb_model.feature_importances_))
    
    print("\n" + "="*50)
    print("Top 5 Important Features (Random Forest):")
    for feat, imp in sorted(rf_importance.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {feat}: {imp:.4f}")
    
    print("\nTop 5 Important Features (XGBoost):")
    for feat, imp in sorted(xgb_importance.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {feat}: {imp:.4f}")
    
    # Save models and encoders
    print("\n" + "="*50)
    print("Saving models and encoders...")
    
    model_artifacts = {
        'rf_model': rf_model,
        'xgb_model': xgb_model,
        'label_encoders': label_encoders,
        'y_encoder': y_encoder,
        'feature_names': X.columns.tolist(),
        'rf_importance': rf_importance,
        'xgb_importance': xgb_importance
    }
    
    joblib.dump(model_artifacts, 'ml_models.pkl')
    
    # Save metadata
    metadata = {
        'trained_at': datetime.now().isoformat(),
        'dataset_size': len(df),
        'rf_accuracy': float(accuracy_score(y_test, rf_pred)),
        'xgb_accuracy': float(accuracy_score(y_test, xgb_pred)),
        'classes': y_encoder.classes_.tolist(),
        'feature_names': X.columns.tolist()
    }
    
    with open('model_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print("✅ Models saved successfully!")
    print(f"  - ml_models.pkl")
    print(f"  - model_metadata.json")
    
    return model_artifacts, metadata

if __name__ == "__main__":
    train_models('/app/cybersecurity_threat_detection_logs.csv')
