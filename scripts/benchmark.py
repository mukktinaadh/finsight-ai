#!/usr/bin/env python3
"""
Performance Benchmark Script
"""

import asyncio
import time
import statistics
import requests
import concurrent.futures
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, track

console = Console()

class PerformanceBenchmark:
    """Performance benchmarking for FinSight AI"""

    def __init__(self):
        self.api_url = "http://localhost:8000"
        self.token = None

    def print_header(self):
        """Print benchmark header"""
        console.print(Panel.fit(
            "[bold blue]⚡ FinSight AI Performance Benchmark[/bold blue]\n"
            "[cyan]Testing system performance and scalability[/cyan]",
            border_style="blue"
        ))

    def authenticate(self):
        """Get authentication token"""
        try:
            response = requests.post(f"{self.api_url}/auth/token", timeout=5)
            if response.status_code == 200:
                self.token = response.json().get("access_token", "demo-token")
                return True
            else:
                console.print("❌ Authentication failed", style="red")
                return False
        except:
            console.print("❌ Cannot connect to API", style="red")
            return False

    def make_request(self, request_id):
        """Make a single API request"""
        transaction = {
            "user_id": f"benchmark_user_{request_id}",
            "amount": 100.0 + (request_id % 100),
            "merchant": f"Benchmark Store {request_id}",
            "location": "Benchmark City, CA",
            "timestamp": datetime.now().isoformat()
        }

        headers = {"Authorization": f"Bearer {self.token}"}

        start_time = time.time()
        try:
            response = requests.post(
                f"{self.api_url}/transactions/score",
                json=transaction,
                headers=headers,
                timeout=10
            )
            end_time = time.time()

            if response.status_code == 200:
                return {
                    "success": True,
                    "duration": end_time - start_time,
                    "status_code": response.status_code,
                    "fraud_score": response.json().get("fraud_score", 0)
                }
            else:
                return {
                    "success": False,
                    "duration": end_time - start_time,
                    "status_code": response.status_code
                }
        except Exception as e:
            end_time = time.time()
            return {
                "success": False,
                "duration": end_time - start_time,
                "error": str(e)
            }

    def run_sequential_benchmark(self, num_requests=50):
        """Run sequential requests benchmark"""
        console.print(f"\n🔄 [bold]Sequential Benchmark[/bold] ({num_requests} requests)")

        results = []
        start_time = time.time()

        for i in track(range(num_requests), description="Processing..."):
            result = self.make_request(i)
            results.append(result)

        total_time = time.time() - start_time
        return results, total_time

    def run_concurrent_benchmark(self, num_requests=50, max_workers=10):
        """Run concurrent requests benchmark"""
        console.print(f"\n⚡ [bold]Concurrent Benchmark[/bold] ({num_requests} requests, {max_workers} workers)")

        start_time = time.time()

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            with Progress() as progress:
                task = progress.add_task("Processing...", total=num_requests)

                # Submit all requests
                futures = [executor.submit(self.make_request, i) for i in range(num_requests)]

                # Collect results
                results = []
                for future in concurrent.futures.as_completed(futures):
                    results.append(future.result())
                    progress.advance(task)

        total_time = time.time() - start_time
        return results, total_time

    def analyze_results(self, results, total_time, benchmark_type):
        """Analyze benchmark results"""
        successful_requests = [r for r in results if r["success"]]
        failed_requests = [r for r in results if not r["success"]]

        if not successful_requests:
            console.print("❌ No successful requests", style="red")
            return

        # Calculate metrics
        durations = [r["duration"] for r in successful_requests]
        success_rate = len(successful_requests) / len(results)
        avg_duration = statistics.mean(durations)
        median_duration = statistics.median(durations)
        p95_duration = sorted(durations)[int(0.95 * len(durations))]
        requests_per_second = len(results) / total_time

        # Create results table
        table = Table(title=f"📊 {benchmark_type} Results")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="white")

        table.add_row("Total Requests", str(len(results)))
        table.add_row("Successful", str(len(successful_requests)))
        table.add_row("Failed", str(len(failed_requests)))
        table.add_row("Success Rate", f"{success_rate:.1%}")
        table.add_row("Total Time", f"{total_time:.2f}s")
        table.add_row("Requests/Second", f"{requests_per_second:.1f}")
        table.add_row("Avg Response Time", f"{avg_duration*1000:.1f}ms")
        table.add_row("Median Response Time", f"{median_duration*1000:.1f}ms")
        table.add_row("95th Percentile", f"{p95_duration*1000:.1f}ms")
        table.add_row("Min Response Time", f"{min(durations)*1000:.1f}ms")
        table.add_row("Max Response Time", f"{max(durations)*1000:.1f}ms")

        console.print(table)

        # Performance evaluation
        self.evaluate_performance(avg_duration * 1000, requests_per_second, success_rate)

    def evaluate_performance(self, avg_response_time_ms, rps, success_rate):
        """Evaluate system performance"""
        console.print()

        # Performance grading
        if avg_response_time_ms < 50 and rps > 20 and success_rate > 0.99:
            grade = "🏆 EXCELLENT"
            color = "green"
            message = "Production ready! Outstanding performance."
        elif avg_response_time_ms < 100 and rps > 10 and success_rate > 0.95:
            grade = "🥇 VERY GOOD"
            color = "green"
            message = "Great performance for production workloads."
        elif avg_response_time_ms < 200 and rps > 5 and success_rate > 0.90:
            grade = "🥈 GOOD"
            color = "yellow"
            message = "Solid performance, suitable for most use cases."
        elif avg_response_time_ms < 500 and rps > 2 and success_rate > 0.80:
            grade = "🥉 ACCEPTABLE"
            color = "yellow"
            message = "Acceptable for development and testing."
        else:
            grade = "❌ NEEDS IMPROVEMENT"
            color = "red"
            message = "Performance optimization recommended."

        console.print(Panel(
            f"[bold]{grade}[/bold]\n{message}",
            title="🎯 Performance Grade",
            border_style=color
        ))

    async def run_full_benchmark(self):
        """Run complete benchmark suite"""
        self.print_header()

        # Check API availability
        console.print("🔍 Checking API availability...")
        if not self.authenticate():
            return

        console.print("✅ API is accessible", style="green")

        # Sequential benchmark
        seq_results, seq_time = self.run_sequential_benchmark(50)
        self.analyze_results(seq_results, seq_time, "Sequential")

        # Concurrent benchmark
        conc_results, conc_time = self.run_concurrent_benchmark(50, 10)
        self.analyze_results(conc_results, conc_time, "Concurrent")

        # Final recommendations
        console.print()
        console.print(Panel(
            "[bold yellow]💡 Optimization Tips:[/bold yellow]\n"
            "• Use connection pooling for higher throughput\n"
            "• Implement caching for frequently accessed data\n"
            "• Consider load balancing for production\n"
            "• Monitor system resources during peak loads\n"
            "• Tune database connection limits",
            title="Performance Optimization",
            border_style="yellow"
        ))

async def main():
    benchmark = PerformanceBenchmark()
    await benchmark.run_full_benchmark()

if __name__ == "__main__":
    asyncio.run(main())
