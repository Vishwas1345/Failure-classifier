import os
import re
import time
import pickle
from typing import Dict, List
from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from dotenv import load_dotenv

import sys
# Make sure src directory is on path for loading pickle correctly
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from api.schemas import ClassificationRequest, ClassificationResponse, SourceDocument
from rag.retrieve import retrieve
from llm.explain import generate_explanation

# Load environment variables
load_dotenv()

app = FastAPI(
    title="Test Triage Assistant API",
    description="Hybrid ML + LLM automated test failure triage system.",
    version="1.0.0"
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load classifier model
MODEL_PATH = os.path.join("src", "model", "classifier.pkl")
model_data = None

@app.on_event("startup")
def load_model():
    global model_data
    if not os.path.exists(MODEL_PATH):
        raise RuntimeError(f"Model file not found at {MODEL_PATH}. Please run training script first: python src/train.py")
    
    with open(MODEL_PATH, "rb") as f:
        model_data = pickle.load(f)
    print(f"Classifier loaded successfully. Classes: {model_data['classes']}")

# Simple in-memory rate limiting store: client IP -> list of request timestamps
RATE_LIMIT_WINDOW_SEC = 60
RATE_LIMIT_MAX_REQUESTS = 15
rate_limit_store: Dict[str, List[float]] = {}

def check_rate_limit(request: Request):
    """
    Validates that a client IP has not exceeded the maximum request limit.
    """
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    
    # Initialize or clean history
    history = rate_limit_store.get(client_ip, [])
    history = [t for t in history if now - t < RATE_LIMIT_WINDOW_SEC]
    rate_limit_store[client_ip] = history
    
    if len(history) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Maximum 15 requests per minute allowed."
        )
    
    rate_limit_store[client_ip].append(now)

def sanitize_and_check_injection(text: str):
    """
    Checks for common prompt injection patterns in input strings.
    """
    injection_patterns = [
        r"ignore\s+(?:all\s+)?previous\s+instructions",
        r"system\s+prompt",
        r"override\s+classification",
        r"you\s+are\s+now\s+a",
        r"bypass\s+security",
        r"instead\s+of\s+classifying",
        r"do\s+not\s+classify",
        r"tell\s+me\s+a\s+joke"
    ]
    for pattern in injection_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Security validation failed: potential prompt injection detected in log contents."
            )

@app.get("/health")
def health_check():
    """
    Basic health check endpoint.
    """
    return {"status": "healthy", "timestamp": time.time()}

@app.post("/classify", response_model=ClassificationResponse, dependencies=[Depends(check_rate_limit)])
def classify_failure(payload: ClassificationRequest):
    """
    Classifies a test failure log using the ML model. 
    If confidence is below the threshold, queries RAG and uses Claude to write a detailed diagnosis.
    """
    if model_data is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Classifier model is not loaded yet."
        )
        
    # Input validation / prompt injection checks
    sanitize_and_check_injection(payload.error_message)
    sanitize_and_check_injection(payload.stack_trace_snippet)
    sanitize_and_check_injection(payload.test_name)
    
    # Prepare record for classifier
    record = {
        "error_message": payload.error_message,
        "stack_trace_snippet": payload.stack_trace_snippet,
        "retry_count": payload.retry_count,
        "duration_ms": payload.duration_ms
    }
    
    try:
        # Extract features and predict
        extractor = model_data["extractor"]
        classifier = model_data["classifier"]
        
        X_vec = extractor.transform([record])
        probs = classifier.predict_proba(X_vec)[0]
        
        max_idx = probs.argmax()
        predicted_label = classifier.classes_[max_idx]
        confidence = float(probs[max_idx])
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Classification pipeline error: {str(e)}"
        )
        
    threshold = float(os.getenv("CLASSIFY_CONFIDENCE_THRESHOLD", "0.85"))
    
    # Case 1: High confidence prediction -> return immediately
    if confidence >= threshold:
        return ClassificationResponse(
            predicted_label=predicted_label,
            confidence=confidence,
            fallback_triggered=False
        )
        
    # Case 2: Low confidence prediction -> Query RAG and call Anthropic Claude
    print(f"Confidence {confidence:.4f} is below threshold {threshold}. Triggering RAG & LLM Fallback...")
    
    # 1. Query RAG
    query_text = f"{payload.error_message}\n{payload.stack_trace_snippet}"
    rag_sources = retrieve(query_text, k=3)
    
    # Format source documents
    sources = [
        SourceDocument(
            text=src["text"],
            metadata=src["metadata"],
            score=src["score"]
        ) for src in rag_sources
    ]
    
    # 2. Call Ollama Local LLM
    context_text = "\n\n".join([f"Source: {src.metadata.get('source')}\n{src.text}" for src in sources])
    llm_result = generate_explanation(
        test_name=payload.test_name,
        error_message=payload.error_message,
        stack_trace_snippet=payload.stack_trace_snippet,
        retry_count=payload.retry_count,
        duration_ms=payload.duration_ms,
        predicted_label=predicted_label,
        confidence=confidence,
        context_text=context_text
    )

    # LLM overrides the ML label when fallback is triggered
    final_label = llm_result.get("label", predicted_label)
    explanation = llm_result.get("explanation", "")

    return ClassificationResponse(
        predicted_label=final_label,
        confidence=confidence,
        fallback_triggered=True,
        explanation=explanation,
        sources=sources
    )

# Serve dashboard static files at /static
dashboard_dir = os.path.join(os.path.dirname(__file__), "..", "dashboard")
if os.path.exists(dashboard_dir):
    app.mount("/static", StaticFiles(directory=dashboard_dir), name="static")
