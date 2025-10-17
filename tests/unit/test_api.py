import pytest
import asyncio
from httpx import AsyncClient
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from services.api.main import app

client = TestClient(app)

def test_health_endpoint():
    """Test the health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"

def test_root_endpoint():
    """Test the root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data

def test_auth_token():
    """Test authentication token generation"""
    response = client.post("/auth/token")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "token_type" in data

def test_transaction_scoring():
    """Test transaction scoring endpoint"""
    # Get auth token
    auth_response = client.post("/auth/token")
    token = auth_response.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # Test normal transaction
    transaction = {
        "user_id": "test_user",
        "amount": 50.0,
        "merchant": "Test Store",
        "location": "San Francisco, CA"
    }

    response = client.post("/transactions/score", json=transaction, headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert "transaction_id" in data
    assert "fraud_score" in data
    assert "risk_level" in data
    assert "decision" in data
    assert 0 <= data["fraud_score"] <= 1

def test_high_risk_transaction():
    """Test high-risk transaction detection"""
    # Get auth token
    auth_response = client.post("/auth/token")
    token = auth_response.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # Test suspicious transaction
    transaction = {
        "user_id": "test_user", 
        "amount": 5000.0,  # High amount
        "merchant": "SuspiciousStore",  # Suspicious name
        "location": "Unknown Location"
    }

    response = client.post("/transactions/score", json=transaction, headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert data["fraud_score"] > 0.5  # Should be flagged as risky

def test_invalid_transaction():
    """Test invalid transaction data"""
    # Get auth token
    auth_response = client.post("/auth/token")
    token = auth_response.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # Test invalid transaction (negative amount)
    transaction = {
        "user_id": "test_user",
        "amount": -50.0,  # Invalid negative amount
        "merchant": "Test Store",
        "location": "San Francisco, CA"
    }

    response = client.post("/transactions/score", json=transaction, headers=headers)
    assert response.status_code == 422  # Validation error

def test_unauthorized_access():
    """Test unauthorized access"""
    transaction = {
        "user_id": "test_user",
        "amount": 50.0,
        "merchant": "Test Store", 
        "location": "San Francisco, CA"
    }

    # No authorization header
    response = client.post("/transactions/score", json=transaction)
    assert response.status_code == 403  # Should be forbidden

def test_metrics_endpoint():
    """Test metrics endpoint"""
    response = client.get("/metrics")
    assert response.status_code == 200
    # Metrics should be in Prometheus format
    assert "finsight" in response.text.lower()

@pytest.mark.asyncio
async def test_concurrent_requests():
    """Test concurrent transaction scoring"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Get auth token
        auth_response = await ac.post("/auth/token")
        token = auth_response.json()["access_token"]

        headers = {"Authorization": f"Bearer {token}"}

        # Create multiple concurrent requests
        tasks = []
        for i in range(10):
            transaction = {
                "user_id": f"user_{i}",
                "amount": 100.0 + i,
                "merchant": f"Store_{i}",
                "location": "Test City"
            }
            task = ac.post("/transactions/score", json=transaction, headers=headers)
            tasks.append(task)

        # Execute all requests concurrently
        responses = await asyncio.gather(*tasks)

        # All should succeed
        for response in responses:
            assert response.status_code == 200
            data = response.json()
            assert "fraud_score" in data
