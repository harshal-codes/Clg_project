import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from imblearn.over_sampling import SMOTE
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.pipeline import Pipeline
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import ipaddress
import re

# Set random seed for reproducibility
np.random.seed(42)

# Load and preprocess data
def load_and_preprocess_data(filepath):
    # Load data
    df = pd.read_csv(filepath)
    
    # Clean up column names (remove leading/trailing spaces)
    df.columns = df.columns.str.strip()
    
    # Convert timestamp to datetime and extract features
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
    
    # Extract IP-based features
    def extract_ip_features(ip_series):
        def is_private(ip):
            try:
                return ipaddress.ip_address(ip).is_private
            except:
                return False
                
        ip_series = ip_series.astype(str)
        return pd.DataFrame({
            'is_private': ip_series.apply(is_private).astype(int)
        })
    
    # Extract features from source and destination IPs
    source_ip_features = extract_ip_features(df['source_ip'])
    dest_ip_features = extract_ip_features(df['dest_ip'])
    
    # User agent analysis
    def extract_ua_features(ua_series):
        def get_ua_type(ua):
            ua = str(ua).lower()
            if 'mozilla' in ua:
                return 'browser'
            elif 'curl' in ua:
                return 'script'
            elif 'nmap' in ua or 'sqlmap' in ua:
                return 'security_tool'
            else:
                return 'other'
                
        return pd.get_dummies(ua_series.apply(get_ua_type), prefix='ua')
    
    ua_features = extract_ua_features(df['user_agent'])
    
    # Request path analysis
    df['path_length'] = df['request_path'].str.len()
    df['has_extension'] = df['request_path'].str.contains('\\.', regex=True, na=False).astype(int)
    df['is_api'] = df['request_path'].str.contains('api|v[0-9]+', case=False, regex=True).astype(int)
    
    # Protocol encoding
    protocol_encoder = LabelEncoder()
    df['protocol_encoded'] = protocol_encoder.fit_transform(df['protocol'])
    
    # Action encoding
    df['action_encoded'] = (df['action'] == 'allowed').astype(int)
    
    # Combine all features
    X = pd.concat([
        df[['hour', 'day_of_week', 'is_weekend', 'bytes_transferred', 
            'path_length', 'has_extension', 'is_api', 'protocol_encoded', 
            'action_encoded']],
        source_ip_features.add_prefix('src_'),
        dest_ip_features.add_prefix('dst_'),
        ua_features
    ], axis=1)
    
    # Target variable
    y = df['threat_label']
    
    return X, y, df

# Train and evaluate model
def train_and_evaluate(X, y):
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    
    # Handle class imbalance with SMOTE
    smote = SMOTE(random_state=42)
    X_train_resampled, y_train_resampled = smote.fit_resample(X_train, y_train)
    
    # Create pipeline
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(
            n_estimators=200,
            class_weight='balanced',
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        ))
    ])
    
    # Cross-validation
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(pipeline, X_train_resampled, y_train_resampled, 
                               cv=cv, scoring='f1_weighted')
    
    print(f"Cross-validation F1 score: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
    
    # Train final model
    pipeline.fit(X_train_resampled, y_train_resampled)
    
    # Evaluate on test set
    y_pred = pipeline.predict(X_test)
    
    print("\n=== Test Set Performance ===")
    print(classification_report(y_test, y_pred))
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': X.columns,
        'importance': pipeline.named_steps['classifier'].feature_importances_
    }).sort_values('importance', ascending=False)
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x='importance', y='feature', data=feature_importance.head(15))
    plt.title('Top 15 Important Features')
    plt.tight_layout()
    plt.savefig('feature_importance.png')
    
    # Confusion matrix
    plt.figure(figsize=(8, 6))
    cm = confusion_matrix(y_test, y_pred, labels=sorted(y.unique()))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=sorted(y.unique()),
                yticklabels=sorted(y.unique()))
    plt.title('Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig('confusion_matrix_enhanced.png')
    
    return pipeline, X_test, y_test

def main():
    print("Loading and preprocessing data...")
    X, y, df = load_and_preprocess_data('cybersecurity_threat_detection_logs.csv')
    
    print("\n=== Class Distribution ===")
    print(y.value_counts())
    
    print("\nTraining and evaluating model...")
    model, X_test, y_test = train_and_evaluate(X, y)
    
    # Save the model
    joblib.dump(model, 'threat_detection_model.joblib')
    print("\nModel saved as 'threat_detection_model.joblib'")
    
    print("\n=== Analysis Complete ===")
    print("Check the following files for results:")
    print("- feature_importance.png: Shows the most important features")
    print("- confusion_matrix_enhanced.png: Shows model performance by class")
    print("- threat_detection_model.joblib: The trained model file")

if __name__ == "__main__":
    main()
