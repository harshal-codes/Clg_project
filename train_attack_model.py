import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.model_selection import cross_val_score
import joblib

# Set style for plots
plt.style.use('seaborn-v0_8')
sns.set_palette('viridis')

# Set the figure DPI for better resolution
plt.rcParams['figure.dpi'] = 120
plt.rcParams['savefig.dpi'] = 300

def load_data():
    """Load preprocessed data"""
    print("Loading preprocessed data...")
    df = pd.read_csv('processed_attack_data.csv')
    X_train, X_test, y_train, y_test = joblib.load('train_test_data.joblib')
    return df, X_train, X_test, y_train, y_test

def train_random_forest(X_train, y_train):
    """Train and evaluate Random Forest model"""
    print("\nTraining Random Forest model...")
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced'
    )
    
    # Cross-validation
    cv_scores = cross_val_score(rf, X_train, y_train, cv=5, scoring='f1_macro')
    print(f"Cross-validation F1 scores: {cv_scores}")
    print(f"Mean CV F1: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
    
    # Final training
    rf.fit(X_train, y_train)
    joblib.dump(rf, 'random_forest_model.joblib')
    return rf

def train_xgboost(X_train, y_train):
    """Train and evaluate XGBoost model"""
    print("\nTraining XGBoost model...")
    
    # Ensure y_train is binary (0 and 1)
    from sklearn.preprocessing import LabelEncoder
    le = LabelEncoder()
    y_train_encoded = le.fit_transform(y_train)
    
    # Calculate scale_pos_weight for imbalanced classes
    scale_pos_weight = (y_train_encoded == 0).sum() / (y_train_encoded == 1).sum()
    
    xgb = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        random_state=42,
        n_jobs=-1,
        scale_pos_weight=scale_pos_weight,
        use_label_encoder=False,
        eval_metric='logloss',
        objective='binary:logistic'
    )
    
    # Perform cross-validation
    cv_scores = cross_val_score(xgb, X_train, y_train_encoded, cv=5, scoring='f1_macro')
    print(f"Cross-validation F1 scores: {cv_scores}")
    print(f"Mean CV F1: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
    
    return xgb, y_train_encoded, le

def evaluate_model(model, X_test, y_test, model_name):
    """Evaluate model performance"""
    print(f"\nEvaluating {model_name}...")
    y_pred = model.predict(X_test)
    
    # Get unique classes in predictions and actuals
    unique_pred = np.unique(y_pred)
    unique_test = np.unique(y_test)
    
    # Classification report
    print("\nClassification Report:")
    
    # Only include target names for classes that exist in the data
    target_names = []
    if 0 in unique_test or 0 in unique_pred:
        target_names.append('Benign')
    if 1 in unique_test or 1 in unique_pred:
        target_names.append('Malicious')
    
    # If no target names matched, use default
    if not target_names:
        target_names = ['Class 0', 'Class 1']
    
    print(classification_report(y_test, y_pred, target_names=target_names, zero_division=0))
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    plt.figure(figsize=(8, 6))
    
    # Create appropriate labels based on available classes
    labels = []
    if 0 in unique_test or 0 in unique_pred:
        labels.append('Benign')
    if 1 in unique_test or 1 in unique_pred:
        labels.append('Malicious')
    
    # If no labels, use default
    if not labels:
        labels = ['Class 0', 'Class 1']
    
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=labels,
                yticklabels=labels)
    plt.title(f'Confusion Matrix - {model_name}')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(f'confusion_matrix_{model_name.lower().replace(" ", "_")}.png')
    plt.close()

def plot_feature_importance(model, feature_names, model_name, top_n=20):
    """Plot feature importance"""
    if hasattr(model, 'feature_importances_'):
        importances = model.feature_importances_
        indices = np.argsort(importances)[::-1]
        
        plt.figure(figsize=(12, 8))
        plt.title(f'Feature Importances - {model_name}')
        plt.bar(range(top_n), importances[indices][:top_n], align='center')
        plt.xticks(range(top_n), [feature_names[i] for i in indices[:top_n]], rotation=90)
        plt.tight_layout()
        plt.savefig(f'feature_importance_{model_name.lower().replace(" ", "_")}.png')
        plt.close()

def analyze_data(df):
    """Analyze and visualize the dataset"""
    print("\nAnalyzing dataset...")
    
    # Attack type distribution
    plt.figure(figsize=(12, 6))
    df['Attack Type'].value_counts().plot(kind='bar')
    plt.title('Distribution of Attack Types')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig('attack_type_distribution.png')
    plt.close()
    
    # Category distribution
    plt.figure(figsize=(10, 6))
    df['Category'].value_counts().plot(kind='pie', autopct='%1.1f%%')
    plt.title('Distribution of Attack Categories')
    plt.ylabel('')
    plt.tight_layout()
    plt.savefig('category_distribution.png')
    plt.close()

def main():
    # Load data
    df, X_train, X_test, y_train, y_test = load_data()
    
    # Analyze data
    analyze_data(df)
    
    # Train and evaluate models
    rf_model = train_random_forest(X_train, y_train)
    xgb_model, y_train_encoded, label_encoder = train_xgboost(X_train, y_train)
    
    # Fit XGBoost model
    xgb_model.fit(X_train, y_train_encoded)
    joblib.dump(xgb_model, 'xgboost_model.joblib')
    
    # Evaluate models
    evaluate_model(rf_model, X_test, y_test, "Random Forest")
    
    # Prepare test data for XGBoost evaluation
    y_test_encoded = label_encoder.transform(y_test)
    evaluate_model(xgb_model, X_test, y_test_encoded, "XGBoost")
    
    # Plot feature importance
    tfidf = joblib.load('tfidf_vectorizer.joblib')
    feature_names = list(tfidf.get_feature_names_out()) + ['desc_length', 'steps_length', 'num_tools', 'Category_encoded', 'Target Type_encoded']
    
    plot_feature_importance(rf_model, feature_names, "Random Forest")
    plot_feature_importance(xgb_model, feature_names, "XGBoost")
    
    print("\nTraining and analysis complete!")

if __name__ == "__main__":
    main()
