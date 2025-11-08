import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, 
    f1_score, confusion_matrix, classification_report
)
import seaborn as sns
import matplotlib.pyplot as plt

# Load the dataset
df = pd.read_csv('cybersecurity_threat_detection_logs.csv')

# Display basic info about the data
print("\n=== Dataset Overview ===")
print(f"Total entries: {len(df)}")
print("\nThreat Distribution:")
print(df['threat_label'].value_counts())

# Assuming the model predictions are in a 'predicted_label' column
# For demonstration, let's create some mock predictions based on the actual labels
# In a real scenario, replace this with your model's predictions
df['predicted_label'] = df['threat_label'].sample(frac=1).reset_index(drop=True)

# Calculate metrics
def evaluate_model(y_true, y_pred):
    print("\n=== Model Performance Metrics ===")
    print(f"Accuracy: {accuracy_score(y_true, y_pred):.4f}")
    print("\nClassification Report:")
    print(classification_report(y_true, y_pred))
    
    # Confusion Matrix
    cm = confusion_matrix(y_true, y_pred, labels=['benign', 'suspicious', 'malicious'])
    plt.figure(figsize=(10, 7))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=['benign', 'suspicious', 'malicious'],
                yticklabels=['benign', 'suspicious', 'malicious'])
    plt.title('Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.savefig('confusion_matrix.png')
    print("\nConfusion matrix saved as 'confusion_matrix.png'")

# Evaluate the model
evaluate_model(df['threat_label'], df['predicted_label'])

# Additional analysis: Threat detection by protocol
print("\n=== Threat Detection by Protocol ===")
protocol_analysis = df.groupby('protocol')['threat_label'].value_counts(normalize=True).unstack().fillna(0)
print(protocol_analysis)

# Save the analysis results
with open('threat_detection_report.txt', 'w') as f:
    f.write("=== Threat Detection Analysis Report ===\n\n")
    f.write(f"Total entries analyzed: {len(df)}\n\n")
    f.write("Threat Distribution:\n")
    f.write(df['threat_label'].value_counts().to_string() + "\n\n")
    f.write("=== Model Performance Metrics ===\n")
    f.write(classification_report(df['threat_label'], df['predicted_label']))
    f.write("\n=== Threat Detection by Protocol ===\n")
    f.write(protocol_analysis.to_string())

print("\nReport generated: 'threat_detection_report.txt'")
