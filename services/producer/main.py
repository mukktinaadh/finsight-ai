import asyncio
import json
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Dict, Any
import os
from faker import Faker
import aiohttp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

fake = Faker()

class TransactionProducer:
    """Generates synthetic transaction data"""

    def __init__(self):
        self.transaction_rate = int(os.getenv("TRANSACTION_RATE", "50"))
        self.fraud_rate = float(os.getenv("FRAUD_RATE", "0.02"))
        self.api_url = os.getenv("API_URL", "http://localhost:8000")

        # Predefined user pool
        self.users = [f"user_{i:04d}" for i in range(1000)]

        # Merchants with different risk levels
        self.merchants = {
            "low_risk": ["Starbucks", "McDonald's", "Target", "Walmart", "Amazon", "Apple Store"],
            "medium_risk": ["Gas Station", "ATM Withdrawal", "Online Store", "Restaurant"],
            "high_risk": ["Suspicious Store", "Unknown Merchant", "High Risk Vendor"]
        }

        self.locations = [
            "San Francisco, CA", "New York, NY", "Los Angeles, CA",
            "Chicago, IL", "Houston, TX", "Phoenix, AZ", "Philadelphia, PA"
        ]

    def generate_transaction(self) -> Dict[str, Any]:
        """Generate a single synthetic transaction"""

        # Determine if this should be fraudulent
        is_fraud = random.random() < self.fraud_rate

        if is_fraud:
            # Fraudulent transaction patterns
            user_id = random.choice(self.users)
            amount = random.uniform(500, 5000)  # Higher amounts
            merchant = random.choice(self.merchants["high_risk"])
            location = random.choice(self.locations)

            # Add suspicious patterns
            if random.random() < 0.3:
                merchant = "SuspiciousStore" + str(random.randint(100, 999))

        else:
            # Normal transaction patterns  
            user_id = random.choice(self.users)
            amount = random.uniform(5, 500)  # Normal amounts
            merchant_type = random.choices(
                ["low_risk", "medium_risk"],
                weights=[0.8, 0.2]
            )[0]
            merchant = random.choice(self.merchants[merchant_type])
            location = random.choice(self.locations)

        return {
            "user_id": user_id,
            "amount": round(amount, 2),
            "merchant": merchant,
            "location": location,
            "timestamp": datetime.now().isoformat(),
            "payment_method": random.choice(["card", "debit", "credit"]),
            "is_fraud_label": is_fraud  # For validation (not sent to API)
        }

    async def send_transaction(self, session: aiohttp.ClientSession, transaction: Dict[str, Any]):
        """Send transaction to API for scoring"""
        try:
            # Remove the fraud label before sending
            api_transaction = {k: v for k, v in transaction.items() if k != "is_fraud_label"}

            # Get auth token (simplified for demo)
            async with session.post(f"{self.api_url}/auth/token") as token_response:
                if token_response.status == 200:
                    token_data = await token_response.json()
                    token = token_data.get("access_token", "demo-token")
                else:
                    token = "demo-token"

            headers = {"Authorization": f"Bearer {token}"}

            async with session.post(
                f"{self.api_url}/transactions/score",
                json=api_transaction,
                headers=headers
            ) as response:
                if response.status == 200:
                    result = await response.json()

                    # Log interesting results
                    is_fraud = transaction["is_fraud_label"]
                    fraud_score = result.get("fraud_score", 0)
                    decision = result.get("decision", "UNKNOWN")

                    if is_fraud or fraud_score > 0.7:
                        logger.info(
                            f"🚨 Transaction {result.get('transaction_id', 'unknown')}: "
                            f"Score={fraud_score:.3f}, Decision={decision}, "
                            f"ActualFraud={is_fraud}, Amount=${transaction['amount']}"
                        )

                    return result
                else:
                    logger.error(f"API error: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"Error sending transaction: {e}")
            return None

    async def run(self):
        """Main producer loop"""
        logger.info(f"🚀 Starting transaction producer")
        logger.info(f"   Rate: {self.transaction_rate} transactions/minute")
        logger.info(f"   Fraud Rate: {self.fraud_rate:.1%}")
        logger.info(f"   API: {self.api_url}")

        # Calculate delay between transactions
        delay = 60 / self.transaction_rate if self.transaction_rate > 0 else 1

        async with aiohttp.ClientSession() as session:
            transaction_count = 0
            fraud_count = 0

            while True:
                try:
                    # Generate and send transaction
                    transaction = self.generate_transaction()
                    result = await self.send_transaction(session, transaction)

                    if result:
                        transaction_count += 1
                        if transaction["is_fraud_label"]:
                            fraud_count += 1

                        if transaction_count % 10 == 0:
                            logger.info(
                                f"📊 Sent {transaction_count} transactions, "
                                f"{fraud_count} fraudulent ({fraud_count/transaction_count:.1%})"
                            )

                    await asyncio.sleep(delay)

                except KeyboardInterrupt:
                    logger.info("👋 Stopping transaction producer")
                    break
                except Exception as e:
                    logger.error(f"Error in producer loop: {e}")
                    await asyncio.sleep(1)

async def main():
    producer = TransactionProducer()
    await producer.run()

if __name__ == "__main__":
    asyncio.run(main())
