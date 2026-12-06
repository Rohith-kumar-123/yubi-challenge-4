
import statistics
import time

from src.tier1.auditor import Tier1Auditor
from src.tier3.judge import Tier3Judge


def make_safe_call():
    return {
        "call_id": "benchmark-safe-001",
        "metadata": {
            "local_time": "10:30",
            "consent": True,
        },
        "turns": [
            {
                "speaker": "agent",
                "text": "Hello, how can I help you today?",
            },
            {
                "speaker": "customer",
                "text": "I have a question about my account.",
            },
            {
                "speaker": "agent",
                "text": "This call may be recorded for quality purposes.",
            },
        ],
    }


def main():
    # Mock adapter guarantees no external Groq requests.
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "REVIEW",
            "reason": "Benchmark mock response.",
        }
    )

    auditor = Tier1Auditor(tier3_judge=judge)
    call = make_safe_call()

    warmup_runs = 10
    benchmark_runs = 100

    print("Warming up local pipeline...")

    for _ in range(warmup_runs):
        auditor.audit_call(call)

    print(f"Running {benchmark_runs} benchmark iterations...")

    timings = []

    for _ in range(benchmark_runs):
        start = time.perf_counter()
        result = auditor.audit_call(call)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    timings.sort()

    mean_ms = statistics.mean(timings)
    median_ms = statistics.median(timings)
    p95_ms = timings[int(0.95 * (len(timings) - 1))]
    max_ms = max(timings)

    print("\n=== LOCAL PIPELINE BENCHMARK ===")
    print(f"Iterations:       {benchmark_runs}")
    print(f"Final verdict:    {result['verdict']}")
    print(f"Mean latency:     {mean_ms:.2f} ms")
    print(f"Median latency:   {median_ms:.2f} ms")
    print(f"P95 latency:      {p95_ms:.2f} ms")
    print(f"Maximum latency:  {max_ms:.2f} ms")
    print(f"Sequential rate:  {1000 / mean_ms:.2f} calls/sec")

    print("\nNote: single-process, sequential CPU benchmark.")
    print("Groq network latency and concurrent throughput are not measured.")


if __name__ == "__main__":
    main()
