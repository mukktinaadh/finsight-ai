import pytest
import time
import requests
import subprocess
import os
from pathlib import Path

# Test configuration
API_URL = "http://localhost:8000"
DASHBOARD_URL = "http://localhost:3000"

class TestIntegration:
    """Integration tests for FinSight AI system"""

    @classmethod
    def setup_class(cls):
        """Setup test environment"""
        # These tests assume services are already running
        # In CI/CD, we would start services here
        pass

    def test_api_health(self):
        """Test API health endpoint"""
        try:
            response = requests.get(f"{API_URL}/health", timeout=10)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
        except requests.exceptions.RequestException:
            pytest.skip("API service not running")

    def test_dashboard_accessibility(self):
        """Test dashboard accessibility"""
        try:
            response = requests.get(DASHBOARD_URL, timeout=10)
            assert response.status_code == 200
            assert "FinSight AI" in response.text
        except requests.exceptions.RequestException:
            pytest.skip("Dashboard service not running")

    def test_end_to_end_transaction_flow(self):
        """Test complete transaction scoring flow"""
        try:
            # Step 1: Get authentication token
            auth_response = requests.post(f"{API_URL}/auth/token")
            assert auth_response.status_code == 200
            token = auth_response.json()["access_token"]

            headers = {"Authorization": f"Bearer {token}"}

            # Step 2: Submit transaction for scoring
            transaction = {
                "user_id": "integration_test_user",
                "amount": 1250.00,
                "merchant": "Test Integration Merchant",
                "location": "Test Location, CA",
                "timestamp": "2023-01-01T12:00:00Z"
            }

            score_response = requests.post(
                f"{API_URL}/transactions/score",
                json=transaction,
                headers=headers
            )

            assert score_response.status_code == 200
            result = score_response.json()

            # Step 3: Validate response structure
            required_fields = [
                "transaction_id", "fraud_score", "risk_level",
                "decision", "confidence", "processing_time_ms"
            ]

            for field in required_fields:
                assert field in result, f"Missing field: {field}"

            # Step 4: Validate response values
            assert 0 <= result["fraud_score"] <= 1
            assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH"]
            assert result["decision"] in ["APPROVE", "REVIEW", "BLOCK"]
            assert 0 <= result["confidence"] <= 1
            assert result["processing_time_ms"] > 0

            print(f"✅ E2E Test Success - Transaction {result['transaction_id']} scored")

        except requests.exceptions.RequestException:
            pytest.skip("Required services not running")

    def test_fraud_detection_accuracy(self):
        """Test fraud detection with known fraud patterns"""
        try:
            # Get auth token
            auth_response = requests.post(f"{API_URL}/auth/token")
            token = auth_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Test obviously fraudulent transaction
            fraud_transaction = {
                "user_id": "suspicious_user",
                "amount": 9999.99,
                "merchant": "SuspiciousMerchant123",
                "location": "Unknown Location"
            }

            fraud_response = requests.post(
                f"{API_URL}/transactions/score",
                json=fraud_transaction,
                headers=headers
            )

            assert fraud_response.status_code == 200
            fraud_result = fraud_response.json()

            # Should be flagged as high risk
            assert fraud_result["fraud_score"] > 0.3, "Fraud not detected properly"

            # Test normal transaction
            normal_transaction = {
                "user_id": "normal_user",
                "amount": 25.99,
                "merchant": "Starbucks",
                "location": "San Francisco, CA"
            }

            normal_response = requests.post(
                f"{API_URL}/transactions/score", 
                json=normal_transaction,
                headers=headers
            )

            assert normal_response.status_code == 200
            normal_result = normal_response.json()

            # Should not be flagged as fraud
            assert normal_result["fraud_score"] < fraud_result["fraud_score"]

            print(f"✅ Fraud Detection Test - Normal: {normal_result['fraud_score']:.3f}, Fraud: {fraud_result['fraud_score']:.3f}")

        except requests.exceptions.RequestException:
            pytest.skip("API service not running")

    def test_model_consistency(self):
        """Test that models return consistent results"""
        try:
            # Get auth token
            auth_response = requests.post(f"{API_URL}/auth/token")
            token = auth_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Same transaction scored multiple times should give similar results
            transaction = {
                "user_id": "consistency_test",
                "amount": 150.00,
                "merchant": "Consistency Test Store",
                "location": "Test City, CA"
            }

            scores = []
            for i in range(5):
                response = requests.post(
                    f"{API_URL}/transactions/score",
                    json=transaction,
                    headers=headers
                )
                assert response.status_code == 200
                scores.append(response.json()["fraud_score"])
                time.sleep(0.1)  # Small delay between requests

            # Calculate score variance
            import statistics
            score_variance = statistics.variance(scores) if len(scores) > 1 else 0

            # Scores should be reasonably consistent (low variance)
            assert score_variance < 0.01, f"High score variance: {score_variance}"

            print(f"✅ Model Consistency - Scores: {scores}, Variance: {score_variance:.6f}")

        except requests.exceptions.RequestException:
            pytest.skip("API service not running")

    def test_performance_benchmark(self):
        """Test system performance under load"""
        try:
            # Get auth token
            auth_response = requests.post(f"{API_URL}/auth/token")
            token = auth_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Send multiple requests and measure performance
            start_time = time.time()
            response_times = []

            for i in range(20):
                transaction = {
                    "user_id": f"perf_test_{i}",
                    "amount": 100.0 + i,
                    "merchant": f"PerfTest Store {i}",
                    "location": "Performance Test City"
                }

                request_start = time.time()
                response = requests.post(
                    f"{API_URL}/transactions/score",
                    json=transaction,
                    headers=headers
                )
                request_end = time.time()

                assert response.status_code == 200
                response_times.append((request_end - request_start) * 1000)

            total_time = time.time() - start_time
            avg_response_time = sum(response_times) / len(response_times)
            throughput = len(response_times) / total_time

            # Performance assertions
            assert avg_response_time < 500, f"Average response time too high: {avg_response_time:.2f}ms"
            assert throughput > 1, f"Throughput too low: {throughput:.2f} req/sec"

            print(f"✅ Performance Test - Avg: {avg_response_time:.2f}ms, Throughput: {throughput:.2f} req/sec")

        except requests.exceptions.RequestException:
            pytest.skip("API service not running")
