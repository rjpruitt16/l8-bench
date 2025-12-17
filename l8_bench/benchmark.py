"""Benchmark runner for Granville."""

import time
import statistics
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import List, Optional

from .client import GranvilleClient, Response


@dataclass
class BenchmarkResult:
    """Results from a benchmark run."""
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_time_s: float
    latencies_ms: List[float] = field(default_factory=list)

    @property
    def decisions_per_sec(self) -> float:
        """Decisions (successful requests) per second."""
        if self.total_time_s == 0:
            return 0
        return self.successful_requests / self.total_time_s

    @property
    def p50_ms(self) -> float:
        """Median latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        return statistics.median(self.latencies_ms)

    @property
    def p95_ms(self) -> float:
        """95th percentile latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        sorted_latencies = sorted(self.latencies_ms)
        idx = int(len(sorted_latencies) * 0.95)
        return sorted_latencies[min(idx, len(sorted_latencies) - 1)]

    @property
    def p99_ms(self) -> float:
        """99th percentile latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        sorted_latencies = sorted(self.latencies_ms)
        idx = int(len(sorted_latencies) * 0.99)
        return sorted_latencies[min(idx, len(sorted_latencies) - 1)]

    @property
    def avg_ms(self) -> float:
        """Average latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        return statistics.mean(self.latencies_ms)

    @property
    def min_ms(self) -> float:
        """Minimum latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        return min(self.latencies_ms)

    @property
    def max_ms(self) -> float:
        """Maximum latency in milliseconds."""
        if not self.latencies_ms:
            return 0
        return max(self.latencies_ms)


class Benchmark:
    """Benchmark runner for Granville."""

    def __init__(
        self,
        socket_path: str = "/tmp/granville.sock",
        prompt: str = "What is 2+2?",
        max_tokens: int = 64,
    ):
        self.socket_path = socket_path
        self.prompt = prompt
        self.max_tokens = max_tokens

    def _run_single(self, client: GranvilleClient) -> Optional[Response]:
        """Run a single request."""
        try:
            return client.send(
                text=self.prompt,
                max_tokens=self.max_tokens,
                ranked=False,
            )
        except Exception as e:
            print(f"Request failed: {e}")
            return None

    def run(
        self,
        requests: int = 100,
        concurrency: int = 1,
        progress_callback=None,
    ) -> BenchmarkResult:
        """Run benchmark with specified number of requests and concurrency."""
        client = GranvilleClient(self.socket_path)

        if not client.ping():
            raise RuntimeError(f"Cannot connect to Granville at {self.socket_path}")

        latencies = []
        successful = 0
        failed = 0

        start_time = time.perf_counter()

        if concurrency == 1:
            # Sequential execution
            for i in range(requests):
                response = self._run_single(client)
                if response:
                    latencies.append(response.latency_ms)
                    successful += 1
                else:
                    failed += 1

                if progress_callback:
                    progress_callback(i + 1, requests)
        else:
            # Concurrent execution
            with ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [
                    executor.submit(self._run_single, GranvilleClient(self.socket_path))
                    for _ in range(requests)
                ]

                completed = 0
                for future in as_completed(futures):
                    response = future.result()
                    if response:
                        latencies.append(response.latency_ms)
                        successful += 1
                    else:
                        failed += 1

                    completed += 1
                    if progress_callback:
                        progress_callback(completed, requests)

        end_time = time.perf_counter()
        total_time = end_time - start_time

        return BenchmarkResult(
            total_requests=requests,
            successful_requests=successful,
            failed_requests=failed,
            total_time_s=total_time,
            latencies_ms=latencies,
        )
