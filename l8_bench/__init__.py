"""L8 Bench - Benchmark tool for L8 OS"""

__version__ = "0.1.0"

from .client import GranvilleClient
from .benchmark import Benchmark, BenchmarkResult

__all__ = ["GranvilleClient", "Benchmark", "BenchmarkResult"]
