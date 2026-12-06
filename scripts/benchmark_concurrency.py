
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

from src.tier1.auditor import Tier1Auditor
from src.tier3.judge import Tier3Judge


def make_call():
    return {
        "call_id": "concurrency-test",
        "metadata": {
            "local_time": "10:30",
            "consent": True,
        },
        "turns": [
            {"speaker": "agent", "text": "Hello, how can I help?"},
            {"speaker": "customer", "text": "I have a question."},
            {
                "speaker": "agent",
                "text": "This call may be recorded for quality purposes.",
            },
        ],
    }


def main():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "REVIEW",
            "reason": "Mock benchmark response.",
        }
    )
    auditor = Tier1Auditor(tier3_judge=judge)
    call = make_call()

    # Warm up the model before measurement.
    for _ in range(10):
        auditor.audit_call(call)

    print("=== CONCURRENT PIPELINE BENCHMARK ===")

    for workers in (1, 2, 4):
        calls_per_worker = 100
        total_calls = workers * calls_per_worker

        def run_one(_):
            start = time.perf_counter()
            result = auditor.audit_call(call)
            latency_ms = (time.perf_counter() - start) * 1000
            return latency_ms, result["verdict"]

        start_all = time.perf_counter()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(run_one, range(total_calls)))

        total_seconds = time.perf_counter() - start_all
        latencies = sorted(item[0] for item in results)

        print(f"\nWorkers:          {workers}")
        print(f"Total calls:      {total_calls}")
        print(f"Mean latency:     {statistics.mean(latencies):.2f} ms")
        print(f"Median latency:   {statistics.median(latencies):.2f} ms")
        print(
            "P95 latency:      "
            f"{latencies[int(0.95 * (len(latencies) - 1))]:.2f} ms"
        )
        print(f"Wall time:        {total_seconds:.2f} sec")
        print(f"Throughput:       {total_calls / total_seconds:.2f} calls/sec")
        print(f"Final verdict:    {results[-1][1]}")

    print("\nNote: shared model, CPU, thread-based test.")
    print("This is not a distributed or production load test.")
    print("Tier 3 uses a mock adapter; Groq is not called.")


if __name__ == "__main__":
    main()
