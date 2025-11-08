import pandas as pd
import numpy as np
import re
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
import joblib

# Set random seed for reproducibility
np.random.seed(42)

def clean_text(text):
    """Clean and preprocess text data"""
    if pd.isna(text):
        return ""
    
    # Convert to string if not already
    text = str(text)
    
    # Remove special characters and extra whitespace
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Convert to lowercase
    text = text.lower()
    
    return text

def extract_features(df):
    """Extract features from the dataset"""
    print("Extracting features...")
    
    # Clean text columns (strip whitespace from column names)
    df.columns = df.columns.str.strip()
    text_columns = ['Title', 'Scenario Description', 'Attack Steps', 'Tools Used', 'Impact']
    for col in text_columns:
        df[col] = df[col].apply(clean_text)
    
    # Create a combined text feature
    df['combined_text'] = df[text_columns].apply(lambda x: ' '.join(x), axis=1)
    
    # Extract length-based features
    df['desc_length'] = df['Scenario Description'].apply(len)
    df['steps_length'] = df['Attack Steps'].apply(len)
    
    # Count tools used
    df['num_tools'] = df['Tools Used'].apply(lambda x: len(str(x).split(',')) if pd.notna(x) else 0)
    
    # One-hot encode categorical variables
    categorical_cols = ['Category', 'Target Type']
    for col in categorical_cols:
        df[col] = df[col].fillna('unknown')
        le = LabelEncoder()
        df[col+'_encoded'] = le.fit_transform(df[col])
        joblib.dump(le, f'{col}_encoder.joblib')
    
    # Create target variable (binary: 1 for any attack, 0 for benign)
    df['is_malicious'] = 1  # Since this is an attack dataset
    
    return df

def prepare_train_test(df):
    """Prepare train and test sets"""
    print("Preparing train/test split...")
    
    # TF-IDF Vectorization for text data
    tfidf = TfidfVectorizer(
        max_features=1000,  # Limit number of features
        stop_words='english',
        ngram_range=(1, 2)
    )
    
    # Fit and transform the combined text
    tfidf_features = tfidf.fit_transform(df['combined_text'])
    joblib.dump(tfidf, 'tfidf_vectorizer.joblib')
    
    # Get numerical features
    numerical_features = df[['desc_length', 'steps_length', 'num_tools', 'Category_encoded', 'Target Type_encoded']].values
    
    # Combine all features
    from scipy.sparse import hstack
    X = hstack([tfidf_features, numerical_features])
    y = df['is_malicious'].values
    
    # Split into train and test sets
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    return X_train, X_test, y_train, y_test, tfidf

def main():
    print("Loading dataset...")
    try:
        # Load the dataset
        df = pd.read_csv('Attack_Dataset.csv', encoding='latin1')
        
        # Preprocess and extract features
        print("Preprocessing data...")
        df_processed = extract_features(df)
        
        # Save processed data
        df_processed.to_csv('processed_attack_data.csv', index=False)
        print("Saved processed data to 'processed_attack_data.csv'")
        
        # Prepare train/test split
        X_train, X_test, y_train, y_test, tfidf = prepare_train_test(df_processed)
        
        # Save the processed datasets
        joblib.dump((X_train, X_test, y_train, y_test), 'train_test_data.joblib')
        print("Saved train/test data to 'train_test_data.joblib'")
        
        print("\nPreprocessing complete!")
        print(f"Total samples: {len(df)}")
        print(f"Number of features: {X_train.shape[1]}")
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()
