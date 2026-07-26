#!/usr/bin/env python3
import os
import json
import pickle
import sys

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

def main():
    eval_file = os.path.join("eval", "eval_set.json")
    model_path = os.path.join("src", "model", "classifier.pkl")
    
    if not os.path.exists(eval_file):
        print(f"Evaluation set {eval_file} not found.")
        return
        
    if not os.path.exists(model_path):
        print(f"Model file {model_path} not found. Please run training first: python src/train.py")
        return
        
    # Load evaluation cases
    with open(eval_file, "r", encoding="utf-8") as f:
        eval_cases = json.load(f)
        
    # Load model
    with open(model_path, "rb") as f:
        model_data = pickle.load(f)
        
    extractor = model_data["extractor"]
    classifier = model_data["classifier"]
    
    print(f"Loaded {len(eval_cases)} evaluation cases.")
    print(f"{'ID':<4} | {'Test Name':<28} | {'Expected':<12} | {'Predicted':<12} | {'Conf':<6} | {'Result':<6}")
    print("-" * 78)
    
    matches = 0
    for case in eval_cases:
        record = {
            "error_message": case["error_message"],
            "stack_trace_snippet": case["stack_trace_snippet"],
            "retry_count": case["retry_count"],
            "duration_ms": case["duration_ms"]
        }
        
        # Transform and predict
        X_vec = extractor.transform([record])
        probs = classifier.predict_proba(X_vec)[0]
        max_idx = probs.argmax()
        predicted_label = classifier.classes_[max_idx]
        confidence = probs[max_idx]
        
        expected_label = case["expected_label"]
        is_match = predicted_label == expected_label
        result_text = "PASS" if is_match else "FAIL"
        
        if is_match:
            matches += 1
            
        short_name = case["test_name"]
        if len(short_name) > 28:
            short_name = short_name[:25] + "..."
            
        print(f"{case['id']:<4} | {short_name:<28} | {expected_label:<12} | {predicted_label:<12} | {confidence:.1%} | {result_text:<6}")
        
    accuracy = matches / len(eval_cases)
    print("-" * 78)
    print(f"Evaluation Set Accuracy: {accuracy:.1%} ({matches}/{len(eval_cases)})")

if __name__ == "__main__":
    main()
