#!/usr/bin/env python3
import os
import csv
import pickle
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from features import FeatureExtractor

def main():
    labeled_file = os.path.join("data", "labeled", "failures.csv")
    
    # Auto-generate data if it doesn't exist
    if not os.path.exists(labeled_file):
        print(f"Dataset {labeled_file} not found. Running data generator...")
        import subprocess
        # Execute data generator
        subprocess.run(["python", "src/data_gen.py", "--count", "150"], check=True)
        
    print(f"Loading dataset from {labeled_file}...")
    records = []
    y = []
    
    with open(labeled_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append({
                "error_message": row["error_message"],
                "stack_trace_snippet": row["stack_trace_snippet"],
                "retry_count": int(row["retry_count"]),
                "duration_ms": int(row["duration_ms"])
            })
            y.append(row["label"])
            
    print(f"Loaded {len(records)} records.")
    
    # Train/test split
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        records, y, test_size=0.25, random_state=42, stratify=y
    )
    
    print("Extracting features...")
    extractor = FeatureExtractor()
    X_train = extractor.fit_transform(X_train_raw)
    X_test = extractor.transform(X_test_raw)
    
    print("Training Logistic Regression classifier...")
    # Logistic Regression is highly suitable for text classification with TF-IDF features
    clf = LogisticRegression(max_iter=1000, random_state=42)
    clf.fit(X_train, y_train)
    
    print("Evaluating classifier...")
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"\nModel Accuracy: {accuracy:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    # Ensure src/model directory exists
    model_dir = os.path.join("src", "model")
    os.makedirs(model_dir, exist_ok=True)
    
    model_path = os.path.join(model_dir, "classifier.pkl")
    print(f"Saving model artifacts to {model_path}...")
    
    model_artifacts = {
        "extractor": extractor,
        "classifier": clf,
        "classes": clf.classes_.tolist()
    }
    
    with open(model_path, "wb") as f:
        pickle.dump(model_artifacts, f)
        
    print("Training pipeline complete!")

if __name__ == "__main__":
    main()
