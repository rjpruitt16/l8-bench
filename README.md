# L8 Bench

Benchmark tool for [L8 OS](https://github.com/rjpruitt16/l8-os) - measure decisions/second, latency, and throughput.

## Quick Start

```bash
# Install
pip install l8-bench

# Run benchmark against local Granville
l8-bench run --requests 100

# Run with concurrency
l8-bench run --requests 1000 --concurrency 10

# Test priority queue fairness
l8-bench priority --duration 60
```

## Metrics

| Metric | Description |
|--------|-------------|
| Decisions/sec | Prompts processed per second |
| Latency p50 | Median response time |
| Latency p95 | 95th percentile response time |
| Latency p99 | 99th percentile response time |
| Throughput | Total tokens generated per second |

## Example Output

```
L8 Bench v0.1.0
Target: /tmp/granville.sock
Requests: 1000 | Concurrency: 10

Running benchmark...

Results:
  Total time:     45.2s
  Decisions/sec:  22.1

  Latency:
    p50:  412ms
    p95:  891ms
    p99:  1.2s

  Throughput:
    Tokens/sec:   1,842
    Avg tokens:   83.4/response
```

## Commands

### `l8-bench run`
Standard benchmark - fire N requests and measure performance.

```bash
l8-bench run \
  --requests 1000 \
  --concurrency 10 \
  --socket /tmp/granville.sock \
  --prompt "What is 2+2?" \
  --max-tokens 64
```

### `l8-bench priority`
Test priority queue fairness - sends mixed priority requests and measures if CRITICAL tasks preempt LOW.

```bash
l8-bench priority \
  --duration 60 \
  --mix "critical:10,high:20,normal:50,low:20"
```

### `l8-bench soak`
Long-running soak test - sustained load over time.

```bash
l8-bench soak \
  --duration 3600 \
  --rps 10 \
  --output results.json
```

## Output Formats

```bash
# JSON output for CI/CD
l8-bench run --format json > results.json

# CSV for spreadsheets
l8-bench run --format csv > results.csv
```

## Part of L8 OS

L8 Bench is part of the [L8 OS](https://github.com/rjpruitt16/l8-os) stack:
- [Granville](https://github.com/rjpruitt16/granville) - Inference kernel
- [McCoy](https://github.com/rjpruitt16/mccoy) - Agent framework
- [L8 Bench](https://github.com/rjpruitt16/l8-bench) - Benchmarking tool

## License

MIT
