#!/usr/bin/env python3
"""
Model Evaluation Script
"""

import pandas as pd
import numpy as np
import pickle
import logging
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix, roc_curve, auc
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_model_and_data():
    """Load trained model and test data"""

    # Load test data
    data_file = Path("data/sample/synthetic_transactions.csv")
    if not data_file.exists():
        logger.error("Test data not found. Run train_all.py first.")
        return None, None, None, None

    df = pd.read_csv(data_file)

    # Split features and target
    feature_cols = [col for col in df.columns if col != 'is_fraud']
    X = df[feature_cols]
    y = df['is_fraud']

    # Load model
    model_file = Path("models/baseline/xgboost_fraud_model.pkl")
    scaler_file = Path("models/baseline/feature_scaler.pkl")

    if not model_file.exists() or not scaler_file.exists():
        logger.error("Model files not found. Run train_all.py first.")
        return None, None, None, None

    with open(model_file, 'rb') as f:
        model = pickle.load(f)

    with open(scaler_file, 'rb') as f:
        scaler = pickle.load(f)

    return model, scaler, X, y

def evaluate_model():
    """Evaluate the trained model"""
    logger.info("📊 Evaluating FinSight AI models...")

    model, scaler, X, y = load_model_and_data()

    if model is None:
        return

    # Scale features
    X_scaled = scaler.transform(X)

    # Make predictions
    y_pred_proba = model.predict_proba(X_scaled)[:, 1]
    y_pred = (y_pred_proba > 0.5).astype(int)

    # Calculate metrics
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

    accuracy = accuracy_score(y, y_pred)
    precision = precision_score(y, y_pred)
    recall = recall_score(y, y_pred)
    f1 = f1_score(y, y_pred)
    auc_score = roc_auc_score(y, y_pred_proba)

    logger.info("="*50)
    logger.info("📈 Model Performance Metrics")
    logger.info("="*50)
    logger.info(f"Accuracy:  {accuracy:.4f}")
    logger.info(f"Precision: {precision:.4f}")
    logger.info(f"Recall:    {recall:.4f}")
    logger.info(f"F1-Score:  {f1:.4f}")
    logger.info(f"AUC:       {auc_score:.4f}")
    logger.info("="*50)

    print("\nClassification Report:")
    print(classification_report(y, y_pred))

    # Feature importance
    if hasattr(model, 'feature_importances_'):
        logger.info("🔍 Top 10 Most Important Features:")
        feature_names = [f"feature_{i}" for i in range(len(model.feature_importances_))]
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': model.feature_importances_
        }).sort_values('importance', ascending=False)

        for i, row in importance_df.head(10).iterrows():
            logger.info(f"  {row['feature']}: {row['importance']:.4f}")

    # Save evaluation results
    results = {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1_score': f1,
        'auc': auc_score,
        'timestamp': pd.Timestamp.now().isoformat()
    }

    results_file = Path("models/evaluation_results.json")
    import json
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)

    logger.info(f"✅ Evaluation results saved to {results_file}")

if __name__ == "__main__":
    evaluate_model()
