#!/usr/bin/env python3
"""
Generate sample fraud detection dataset
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_sample_data():
    """Create a small sample dataset for demo purposes"""

    # Create sample transactions
    sample_data = [
        # Normal transactions
        {"user_id": "user_001", "amount": 45.99, "merchant": "Starbucks", "location": "San Francisco, CA", "is_fraud": 0},
        {"user_id": "user_002", "amount": 12.50, "merchant": "McDonald's", "location": "New York, NY", "is_fraud": 0},
        {"user_id": "user_003", "amount": 89.99, "merchant": "Target", "location": "Los Angeles, CA", "is_fraud": 0},
        {"user_id": "user_004", "amount": 156.78, "merchant": "Amazon", "location": "Chicago, IL", "is_fraud": 0},
        {"user_id": "user_005", "amount": 23.45, "merchant": "Gas Station", "location": "Houston, TX", "is_fraud": 0},

        # Fraudulent transactions
        {"user_id": "user_006", "amount": 2500.00, "merchant": "SuspiciousStore", "location": "Unknown", "is_fraud": 1},
        {"user_id": "user_007", "amount": 1899.99, "merchant": "HighRiskVendor", "location": "Remote Location", "is_fraud": 1},
        {"user_id": "user_001", "amount": 3000.00, "merchant": "Unknown Merchant", "location": "San Francisco, CA", "is_fraud": 1},
    ]

    df = pd.DataFrame(sample_data)

    # Save to CSV
    data_dir = Path("data/sample")
    data_dir.mkdir(parents=True, exist_ok=True)

    df.to_csv(data_dir / "demo_transactions.csv", index=False)
    logger.info(f"✅ Sample data saved to {data_dir / 'demo_transactions.csv'}")

    # Also create a larger synthetic dataset if needed
    logger.info("📊 For full synthetic dataset, run: python models/train_all.py")

if __name__ == "__main__":
    create_sample_data()
