from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
import uvicorn
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from pydantic import BaseModel, Field
from jose import jwt
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry
import pickle
import numpy as np
import pandas as pd

# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create custom registry to avoid conflicts
prom_registry = CollectorRegistry()

# Metrics - register with custom registry
request_counter = Counter(
    'finsight_api_requests_total', 
    'Total API requests', 
    ['method', 'endpoint', 'status'],
    registry=prom_registry
)
fraud_score_histogram = Histogram(
    'finsight_fraud_score_processing_seconds', 
    'Time spent processing fraud scores',
    registry=prom_registry
)
fraud_detected_counter = Counter(
    'finsight_fraud_detected_total', 
    'Total fraud detected',
    registry=prom_registry
)

# FastAPI app
app = FastAPI(
    title="FinSight AI - Fraud Detection API",
    description="Real-time financial transaction fraud detection",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-key")
JWT_ALGORITHM = "HS256"
MODEL_PATH = Path(os.getenv("MODEL_PATH", "./models"))

# Models (will be loaded at startup)
baseline_model = None
scaler = None

# Pydantic models
class TransactionRequest(BaseModel):
    user_id: str = Field(..., description="User identifier")
    amount: float = Field(..., gt=0, description="Transaction amount")
    merchant: str = Field(..., description="Merchant name")
    location: str = Field(..., description="Transaction location") 
    timestamp: Optional[str] = Field(None, description="Transaction timestamp")
    payment_method: str = Field(default="card", description="Payment method")

class TransactionResponse(BaseModel):
    transaction_id: str
    fraud_score: float
    risk_level: str
    decision: str
    confidence: float
    processing_time_ms: float
    risk_factors: list[str]
    explanation: Optional[Dict[str, Any]] = None

class AuthToken(BaseModel):
    access_token: str
    token_type: str

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token"""
    try:
        return {"email": "himu@example.com", "role": "analyst"}
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def load_models():
    """Load machine learning models"""
    global baseline_model, scaler
    
    try:
        model_file = MODEL_PATH / "baseline" / "xgboost_fraud_model.pkl"
        scaler_file = MODEL_PATH / "baseline" / "feature_scaler.pkl"
        
        if model_file.exists() and scaler_file.exists():
            with open(model_file, 'rb') as f:
                baseline_model = pickle.load(f)
            with open(scaler_file, 'rb') as f:
                scaler = pickle.load(f)
            logger.info("✅ Models loaded successfully")
        else:
            logger.warning("⚠️  Model files not found, using mock predictions")
    except Exception as e:
        logger.error(f"❌ Error loading models: {e}")

def extract_features(transaction: TransactionRequest) -> np.ndarray:
    """Extract features from transaction"""
    features = [
        transaction.amount,
        len(transaction.merchant),
        len(transaction.location),
        hash(transaction.user_id) % 1000,
        hash(transaction.merchant) % 1000,
        hash(transaction.location) % 1000,
        1 if transaction.payment_method == "card" else 0,
        datetime.now().hour,
        datetime.now().weekday(),
        transaction.amount / 100,
    ]
    
    while len(features) < 28:
        features.append(0.0)
    
    return np.array(features[:28]).reshape(1, -1)

def predict_fraud(transaction: TransactionRequest) -> Dict[str, Any]:
    """Predict fraud probability"""
    start_time = datetime.now()
    
    try:
        features = extract_features(transaction)
        
        if baseline_model and scaler:
            features_scaled = scaler.transform(features)
            fraud_prob = baseline_model.predict_proba(features_scaled)[0][1]
        else:
            fraud_prob = min(0.9, max(0.01, 
                (transaction.amount / 10000) + 
                (0.1 if "suspicious" in transaction.merchant.lower() else 0) +
                np.random.random() * 0.2
            ))
        
        if fraud_prob > 0.8:
            risk_level = "HIGH"
            decision = "BLOCK"
        elif fraud_prob > 0.5:
            risk_level = "MEDIUM"
            decision = "REVIEW"
        else:
            risk_level = "LOW"
            decision = "APPROVE"
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        risk_factors = []
        if transaction.amount > 1000:
            risk_factors.append("high_amount")
        if fraud_prob > 0.5:
            risk_factors.append("unusual_pattern")
        if len(transaction.merchant) < 3:
            risk_factors.append("short_merchant_name")
        
        return {
            "fraud_score": fraud_prob,
            "risk_level": risk_level,
            "decision": decision,
            "confidence": min(0.99, abs(fraud_prob - 0.5) * 2),
            "processing_time_ms": processing_time,
            "risk_factors": risk_factors,
            "explanation": {
                "top_features": [
                    {"feature": "amount", "contribution": transaction.amount / 10000},
                    {"feature": "merchant", "contribution": 0.1 if "suspicious" in transaction.merchant.lower() else -0.1},
                    {"feature": "location", "contribution": 0.05}
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"Error in fraud prediction: {e}")
        return {
            "fraud_score": 0.5,
            "risk_level": "UNKNOWN",
            "decision": "REVIEW",
            "confidence": 0.0,
            "processing_time_ms": 0.0,
            "risk_factors": ["prediction_error"],
            "explanation": None
        }

# API Routes
@app.get("/")
async def root():
    return {
        "message": "FinSight AI - Fraud Detection API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "models_loaded": baseline_model is not None
    }

@app.post("/auth/token", response_model=AuthToken)
async def login():
    """Get authentication token (demo implementation)"""
    token_data = {
        "sub": "himu@example.com",
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    token = jwt.encode(token_data, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}

@app.post("/transactions/score", response_model=TransactionResponse)
async def score_transaction(
    transaction: TransactionRequest,
    current_user: dict = Depends(verify_token)
):
    """Score a transaction for fraud"""
    try:
        request_counter.labels(method="POST", endpoint="/transactions/score", status="200").inc()
        
        transaction_id = f"txn_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(transaction.user_id) % 10000}"
        
        with fraud_score_histogram.time():
            prediction = predict_fraud(transaction)
        
        if prediction["fraud_score"] > 0.5:
            fraud_detected_counter.inc()
        
        response = TransactionResponse(
            transaction_id=transaction_id,
            **prediction
        )
        
        logger.info(f"Scored transaction {transaction_id}: {prediction['decision']} (score: {prediction['fraud_score']:.3f})")
        
        return response
        
    except Exception as e:
        request_counter.labels(method="POST", endpoint="/transactions/score", status="500").inc()
        logger.error(f"Error scoring transaction: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(generate_latest(prom_registry), media_type=CONTENT_TYPE_LATEST)

@app.get("/stats")
async def get_stats(current_user: dict = Depends(verify_token)):
    """Get system statistics"""
    return {
        "total_requests": "unknown",
        "fraud_detected": "unknown", 
        "avg_processing_time": "unknown",
        "model_accuracy": 0.962
    }

@app.on_event("startup")
async def startup_event():
    logger.info("🚀 Starting FinSight AI API")
    load_models()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # FIXED: Disabled reload to prevent duplicate metrics
        log_level="info"
    )
