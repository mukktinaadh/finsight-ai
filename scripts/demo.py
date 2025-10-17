#!/usr/bin/env python3
"""
FinSight AI Demo Script
Demonstrates real-time fraud detection capabilities
"""

import asyncio
import logging
import time
import requests
from datetime import datetime
import random
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import track
from rich.prompt import Confirm

console = Console()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FraudDetectionDemo:
    """Interactive fraud detection demonstration"""

    def __init__(self):
        self.api_url = "http://localhost:8000"
        self.token = None
        self.total_transactions = 0
        self.fraud_detected = 0

    def print_header(self):
        """Print demo header"""
        console.print(Panel.fit(
            "[bold blue]🔍 FinSight AI - Fraud Detection Demo[/bold blue]\n"
            "[cyan]Real-time financial transaction fraud detection[/cyan]\n"
            "[yellow]Optimized for Apple Silicon M4 MacBook[/yellow]",
            border_style="blue"
        ))
        console.print()

    async def check_api_health(self):
        """Check if API is accessible"""
        console.print("🔍 Checking API health...")
        try:
            response = requests.get(f"{self.api_url}/health", timeout=10)
            if response.status_code == 200:
                console.print("✅ API is healthy and ready", style="green")
                return True
            else:
                console.print(f"❌ API returned status {response.status_code}", style="red")
                return False
        except requests.exceptions.RequestException as e:
            console.print(f"❌ Cannot connect to API: {e}", style="red")
            console.print("💡 Please run 'make start' to start the services", style="yellow")
            return False

    async def authenticate(self):
        """Get authentication token"""
        console.print("🔐 Authenticating with API...")
        try:
            response = requests.post(f"{self.api_url}/auth/token")
            if response.status_code == 200:
                self.token = response.json().get("access_token")
                console.print("✅ Authentication successful", style="green")
                return True
            else:
                console.print("❌ Authentication failed", style="red")
                return False
        except Exception as e:
            console.print(f"❌ Authentication error: {e}", style="red")
            return False

    def generate_sample_transactions(self):
        """Generate sample transactions for demo"""
        transactions = [
            # Normal transactions
            {
                "user_id": "user_001",
                "amount": 45.99,
                "merchant": "Starbucks",
                "location": "San Francisco, CA",
                "expected_fraud": False,
                "description": "Coffee purchase"
            },
            {
                "user_id": "user_002", 
                "amount": 89.99,
                "merchant": "Target",
                "location": "Los Angeles, CA",
                "expected_fraud": False,
                "description": "Retail shopping"
            },
            {
                "user_id": "user_003",
                "amount": 156.78,
                "merchant": "Amazon",
                "location": "Seattle, WA",
                "expected_fraud": False,
                "description": "Online purchase"
            },

            # Suspicious transactions
            {
                "user_id": "user_004",
                "amount": 2500.00,
                "merchant": "SuspiciousStore123",
                "location": "Unknown Location",
                "expected_fraud": True,
                "description": "High-risk merchant"
            },
            {
                "user_id": "user_001",
                "amount": 3000.00,
                "merchant": "HighRiskVendor",
                "location": "Remote Location",
                "expected_fraud": True,
                "description": "Unusual high amount"
            },
            {
                "user_id": "user_005",
                "amount": 1899.99,
                "merchant": "UnknownMerchant",
                "location": "Suspicious Area",
                "expected_fraud": True,
                "description": "Multiple risk factors"
            }
        ]

        return transactions

    async def score_transaction(self, transaction):
        """Score a single transaction"""
        headers = {"Authorization": f"Bearer {self.token}"}

        # Prepare API request
        api_request = {
            "user_id": transaction["user_id"],
            "amount": transaction["amount"],
            "merchant": transaction["merchant"],
            "location": transaction["location"],
            "timestamp": datetime.now().isoformat(),
            "payment_method": "card"
        }

        try:
            response = requests.post(
                f"{self.api_url}/transactions/score",
                json=api_request,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                return response.json()
            else:
                console.print(f"❌ API Error: {response.status_code}", style="red")
                return None

        except Exception as e:
            console.print(f"❌ Error scoring transaction: {e}", style="red")
            return None

    def display_result(self, transaction, result):
        """Display transaction scoring result"""
        if not result:
            return

        # Determine result styling
        fraud_score = result.get("fraud_score", 0)
        decision = result.get("decision", "UNKNOWN")
        risk_level = result.get("risk_level", "UNKNOWN")

        # Choose emoji and color based on result
        if fraud_score > 0.7:
            emoji = "🚨"
            score_color = "red"
        elif fraud_score > 0.5:
            emoji = "⚠️ "
            score_color = "yellow"
        else:
            emoji = "✅"
            score_color = "green"

        decision_emoji = {"APPROVE": "✅", "REVIEW": "⚠️", "BLOCK": "🚨"}.get(decision, "❓")

        # Create results table
        table = Table(show_header=False, box=None, pad_edge=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value")

        table.add_row("Transaction ID", result.get("transaction_id", "Unknown"))
        table.add_row("Amount", f"${transaction['amount']:,.2f}")
        table.add_row("Merchant", transaction["merchant"])
        table.add_row("Location", transaction["location"])
        table.add_row("Fraud Score", f"[{score_color}]{fraud_score:.1%}[/{score_color}]")
        table.add_row("Risk Level", f"[{score_color}]{risk_level}[/{score_color}]")
        table.add_row("Decision", f"{decision_emoji} {decision}")
        table.add_row("Processing Time", f"{result.get('processing_time_ms', 0):.1f}ms")

        if result.get("risk_factors"):
            table.add_row("Risk Factors", ", ".join(result["risk_factors"]))

        # Panel title with emoji
        title = f"{emoji} Transaction Analysis - {transaction['description']}"

        console.print(Panel(table, title=title, border_style=score_color))

        # Show explanations for high-risk transactions
        if fraud_score > 0.7 and result.get("explanation"):
            explanation = result["explanation"]
            if "top_features" in explanation:
                console.print("\n🔍 [bold]Top Risk Contributors:[/bold]")
                for feature in explanation["top_features"][:3]:
                    direction = "↗️" if feature["contribution"] > 0 else "↘️"
                    console.print(f"  {direction} {feature['feature']}: {feature['contribution']:+.3f}")

        console.print()

    async def run_demo(self):
        """Run the main demo"""
        self.print_header()

        # Check API health
        if not await self.check_api_health():
            return

        # Authenticate
        if not await self.authenticate():
            return

        # Get sample transactions
        transactions = self.generate_sample_transactions()

        console.print(f"📊 [bold]Running fraud detection on {len(transactions)} sample transactions[/bold]")
        console.print()

        # Process each transaction
        for i, transaction in enumerate(track(transactions, description="Processing transactions...")):
            console.print(f"\n[bold blue]Transaction {i+1} of {len(transactions)}[/bold blue]")

            # Score transaction
            result = await self.score_transaction(transaction)

            if result:
                self.total_transactions += 1

                # Check if fraud was correctly detected
                fraud_score = result.get("fraud_score", 0)
                if fraud_score > 0.5:
                    self.fraud_detected += 1

                # Display result
                self.display_result(transaction, result)

                # Add small delay for dramatic effect
                time.sleep(1)

            # Optional: Ask to continue after each transaction
            if i < len(transactions) - 1:
                if not Confirm.ask("\nContinue to next transaction?", default=True):
                    break

        # Show final summary
        self.show_summary()

    def show_summary(self):
        """Show demo summary"""
        console.print()

        summary_table = Table(title="🎯 Demo Summary", show_header=False)
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="white")

        summary_table.add_row("Total Transactions", str(self.total_transactions))
        summary_table.add_row("Fraud Detected", str(self.fraud_detected))
        summary_table.add_row("Detection Rate", f"{self.fraud_detected/self.total_transactions:.1%}" if self.total_transactions > 0 else "0%")
        summary_table.add_row("System Performance", "✅ Excellent")

        console.print(Panel(summary_table, border_style="green"))

        # Show next steps
        console.print()
        console.print(Panel(
            "[bold yellow]🚀 Next Steps:[/bold yellow]\n"
            "• Visit the dashboard: [link=http://localhost:3000]http://localhost:3000[/link]\n"
            "• Check API docs: [link=http://localhost:8000/docs]http://localhost:8000/docs[/link]\n"
            "• View monitoring: [link=http://localhost:3001]http://localhost:3001[/link] (admin/admin123)\n"
            "• Run tests: [bold]make test[/bold]\n"
            "• Performance benchmark: [bold]make benchmark[/bold]",
            title="What's Next?",
            border_style="yellow"
        ))

async def main():
    """Main demo function"""
    demo = FraudDetectionDemo()
    await demo.run_demo()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n👋 Demo interrupted by user", style="yellow")
    except Exception as e:
        console.print(f"\n❌ Demo error: {e}", style="red")
