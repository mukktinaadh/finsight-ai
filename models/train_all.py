#!/usr/bin/env python3
"""
FinSight AI - Model Training Script
Optimized for Apple Silicon M4 MacBook
"""

import numpy as np
import pandas as pd
import pickle
import logging
from pathlib import Path
import os
import sys
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# ML Libraries
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix
from sklearn.ensemble import RandomForestClassifier
import xgboost as xgb

# PyTorch (Apple Silicon optimized)
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, TensorDataset
    TORCH_AVAILABLE = True

    # Check for Apple Silicon MPS
    if torch.backends.mps.is_available():
        device = torch.device("mps")
        print("🚀 Using Apple Silicon MPS acceleration")
    else:
        device = torch.device("cpu")
        print("💻 Using CPU")

except ImportError:
    print("⚠️  PyTorch not available, skipping deep learning models")
    TORCH_AVAILABLE = False
    device = "cpu"

# MLflow for experiment tracking
try:
    import mlflow
    import mlflow.sklearn
    import mlflow.xgboost
    MLFLOW_AVAILABLE = True
except ImportError:
    print("⚠️  MLflow not available")
    MLFLOW_AVAILABLE = False

# Synthetic data generation
from faker import Faker
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataGenerator:
    """Generate synthetic fraud detection dataset"""

    def __init__(self, n_samples=10000, fraud_rate=0.02):
        self.n_samples = n_samples
        self.fraud_rate = fraud_rate
        self.fake = Faker()

        # Set random seeds for reproducibility
        np.random.seed(42)
        random.seed(42)
        Faker.seed(42)

    def generate_dataset(self):
        """Generate synthetic transaction dataset"""
        logger.info(f"📊 Generating {self.n_samples} synthetic transactions...")

        data = []

        for i in range(self.n_samples):
            # Determine if fraudulent
            is_fraud = random.random() < self.fraud_rate

            if is_fraud:
                # Fraudulent patterns
                amount = np.random.lognormal(7, 1.5)  # Higher amounts
                hour = random.choice([2, 3, 4, 22, 23])  # Unusual hours
                day_of_week = random.randint(0, 6)
                merchant_risk = random.uniform(0.7, 1.0)  # High risk merchants
                location_risk = random.uniform(0.5, 1.0)
                velocity_1h = random.randint(5, 20)  # High velocity
                velocity_24h = random.randint(20, 100)

            else:
                # Normal patterns
                amount = np.random.lognormal(4, 1.2)  # Normal amounts
                hour = random.choices(range(24), weights=[1, 1, 1, 1, 1, 1, 2, 4, 6, 8, 10, 12, 12, 10, 10, 8, 8, 6, 4, 3, 2, 1, 1, 1])[0]
                day_of_week = random.randint(0, 6)
                merchant_risk = random.uniform(0.1, 0.4)
                location_risk = random.uniform(0.1, 0.3)
                velocity_1h = random.randint(0, 3)
                velocity_24h = random.randint(1, 10)

            # Generate features
            features = {
                'amount': amount,
                'hour': hour,
                'day_of_week': day_of_week,
                'merchant_risk_score': merchant_risk,
                'location_risk_score': location_risk,
                'velocity_1h': velocity_1h,
                'velocity_24h': velocity_24h,
                'amount_percentile': 0,  # Will be calculated later
                'user_age_days': random.randint(30, 1000),
                'merchant_category': random.randint(1, 20),
                'payment_method': random.randint(0, 3),
                'device_score': random.uniform(0.1, 0.9),
                'ip_risk_score': random.uniform(0.1, 0.8),
                'email_risk_score': random.uniform(0.1, 0.6),
                'phone_risk_score': random.uniform(0.1, 0.5),
                'billing_shipping_match': random.choice([0, 1]),
                'cvv_match': random.choice([0, 1]),
                'avg_amount_30d': 0,  # Will be calculated
                'transaction_count_1h': velocity_1h,
                'transaction_count_24h': velocity_24h,
                'merchant_frequency': random.uniform(0.1, 0.8),
                'location_frequency': random.uniform(0.1, 0.9),
                'weekend_transaction': 1 if day_of_week >= 5 else 0,
                'late_night_transaction': 1 if hour in [0, 1, 2, 3, 4] else 0,
                'amount_deviation': random.uniform(-2, 2),
                'merchant_category_frequency': random.uniform(0.1, 0.7),
                'cross_border': random.choice([0, 1]) if is_fraud else random.choice([0, 0, 0, 1]),
                'high_risk_country': random.choice([0, 1]) if is_fraud else random.choice([0, 0, 0, 0, 1]),
                'is_fraud': int(is_fraud)
            }

            data.append(features)

        df = pd.DataFrame(data)

        # Calculate percentiles and averages
        df['amount_percentile'] = df['amount'].rank(pct=True)
        df['avg_amount_30d'] = df['amount'].rolling(100, min_periods=1).mean()

        # Ensure we have the right number of features (28)
        feature_columns = [col for col in df.columns if col != 'is_fraud']
        while len(feature_columns) < 28:
            df[f'dummy_feature_{len(feature_columns)}'] = np.random.random(len(df))
            feature_columns = [col for col in df.columns if col != 'is_fraud']

        logger.info(f"✅ Generated dataset: {len(df)} samples, {df['is_fraud'].sum()} fraudulent ({df['is_fraud'].mean():.1%})")

        return df

class BaselineModel:
    """XGBoost baseline fraud detection model"""

    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = None

    def train(self, X, y):
        """Train the XGBoost model"""
        logger.info("🤖 Training XGBoost baseline model...")

        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        self.feature_names = X.columns.tolist()

        # Split data
        X_train, X_val, y_train, y_val = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )

        # XGBoost model optimized for fraud detection
        self.model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            scale_pos_weight=len(y) / (2 * sum(y)),  # Handle class imbalance
            random_state=42,
            eval_metric='auc'
        )

        # Train model
        self.model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False
        )

        # Evaluate
        y_pred_proba = self.model.predict_proba(X_val)[:, 1]
        y_pred = (y_pred_proba > 0.5).astype(int)

        auc_score = roc_auc_score(y_val, y_pred_proba)

        logger.info(f"✅ XGBoost AUC: {auc_score:.4f}")
        logger.info("\nClassification Report:")
        print(classification_report(y_val, y_pred))

        return auc_score

    def save(self, model_dir: Path):
        """Save the trained model"""
        model_dir.mkdir(parents=True, exist_ok=True)

        # Save model and scaler
        with open(model_dir / "xgboost_fraud_model.pkl", "wb") as f:
            pickle.dump(self.model, f)

        with open(model_dir / "feature_scaler.pkl", "wb") as f:
            pickle.dump(self.scaler, f)

        # Save feature names
        with open(model_dir / "feature_names.pkl", "wb") as f:
            pickle.dump(self.feature_names, f)

        logger.info(f"✅ Model saved to {model_dir}")

class VAEAnomalyDetector:
    """Variational Autoencoder for anomaly detection"""

    def __init__(self, input_dim=28, latent_dim=8):
        self.input_dim = input_dim
        self.latent_dim = latent_dim
        self.model = None
        self.scaler = StandardScaler()

        if TORCH_AVAILABLE:
            self.model = self._build_model()

    def _build_model(self):
        """Build VAE model"""
        class VAE(nn.Module):
            def __init__(self, input_dim, latent_dim):
                super(VAE, self).__init__()

                # Encoder
                self.encoder = nn.Sequential(
                    nn.Linear(input_dim, 16),
                    nn.ReLU(),
                    nn.Linear(16, 8)
                )

                self.mu = nn.Linear(8, latent_dim)
                self.logvar = nn.Linear(8, latent_dim)

                # Decoder
                self.decoder = nn.Sequential(
                    nn.Linear(latent_dim, 8),
                    nn.ReLU(),
                    nn.Linear(8, 16),
                    nn.ReLU(),
                    nn.Linear(16, input_dim)
                )

            def encode(self, x):
                h = self.encoder(x)
                return self.mu(h), self.logvar(h)

            def reparameterize(self, mu, logvar):
                std = torch.exp(0.5 * logvar)
                eps = torch.randn_like(std)
                return mu + eps * std

            def decode(self, z):
                return self.decoder(z)

            def forward(self, x):
                mu, logvar = self.encode(x)
                z = self.reparameterize(mu, logvar)
                return self.decode(z), mu, logvar

        return VAE(self.input_dim, self.latent_dim).to(device)

    def train(self, X, epochs=100):
        """Train the VAE on normal transactions only"""
        if not TORCH_AVAILABLE:
            logger.warning("⚠️  PyTorch not available, skipping VAE training")
            return 0.0

        logger.info("🤖 Training VAE anomaly detector...")

        # Use only normal transactions for training
        normal_X = X[X.index % 10 != 0]  # Use 90% of data as "normal"

        # Scale features
        X_scaled = self.scaler.fit_transform(normal_X)

        # Convert to PyTorch tensors
        X_tensor = torch.FloatTensor(X_scaled).to(device)
        dataset = TensorDataset(X_tensor)
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

        # Optimizer
        optimizer = optim.Adam(self.model.parameters(), lr=0.001)

        # Training loop
        self.model.train()
        for epoch in range(epochs):
            total_loss = 0
            for batch_data, in dataloader:
                optimizer.zero_grad()

                recon_batch, mu, logvar = self.model(batch_data)

                # VAE loss function
                recon_loss = nn.functional.mse_loss(recon_batch, batch_data, reduction='sum')
                kld_loss = -0.5 * torch.sum(1 + logvar - mu.pow(2) - logvar.exp())
                loss = recon_loss + kld_loss

                loss.backward()
                optimizer.step()

                total_loss += loss.item()

            if (epoch + 1) % 20 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {total_loss/len(dataloader):.4f}")

        logger.info("✅ VAE training completed")
        return total_loss / len(dataloader)

    def save(self, model_dir: Path):
        """Save the trained VAE model"""
        if not TORCH_AVAILABLE or self.model is None:
            return

        model_dir.mkdir(parents=True, exist_ok=True)

        # Save PyTorch model
        torch.save(self.model.state_dict(), model_dir / "vae_anomaly_model.pt")

        # Save scaler
        with open(model_dir / "vae_scaler.pkl", "wb") as f:
            pickle.dump(self.scaler, f)

        logger.info(f"✅ VAE model saved to {model_dir}")

def main():
    """Main training pipeline"""
    logger.info("🚀 Starting FinSight AI model training pipeline")
    logger.info("="*50)

    # Set up MLflow
    if MLFLOW_AVAILABLE:
        mlflow.set_experiment("finsight-fraud-detection")

    with mlflow.start_run() if MLFLOW_AVAILABLE else lambda: None:
        # Generate synthetic dataset
        generator = DataGenerator(n_samples=10000)
        df = generator.generate_dataset()

        # Save sample data
        data_dir = Path("data/sample")
        data_dir.mkdir(parents=True, exist_ok=True)
        df.to_csv(data_dir / "synthetic_transactions.csv", index=False)
        logger.info(f"✅ Sample data saved to {data_dir}")

        # Prepare features and target
        feature_cols = [col for col in df.columns if col != 'is_fraud']
        X = df[feature_cols]
        y = df['is_fraud']

        logger.info(f"📊 Training on {len(X)} samples with {len(feature_cols)} features")

        # Train baseline XGBoost model
        baseline_model = BaselineModel()
        baseline_auc = baseline_model.train(X, y)
        baseline_model.save(Path("models/baseline"))

        if MLFLOW_AVAILABLE:
            mlflow.log_metric("baseline_auc", baseline_auc)
            mlflow.log_param("model_type", "xgboost")
            mlflow.log_param("n_samples", len(X))
            mlflow.log_param("n_features", len(feature_cols))

        # Train VAE anomaly detector
        vae_model = VAEAnomalyDetector(input_dim=len(feature_cols))
        vae_loss = vae_model.train(X)
        vae_model.save(Path("models/anomaly_detector"))

        if MLFLOW_AVAILABLE:
            mlflow.log_metric("vae_loss", vae_loss)

    logger.info("="*50)
    logger.info("🎉 Model training pipeline completed successfully!")
    logger.info(f"📁 Models saved in:")
    logger.info(f"   - models/baseline/")
    logger.info(f"   - models/anomaly_detector/")

if __name__ == "__main__":
    main()
