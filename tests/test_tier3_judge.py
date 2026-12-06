
from src.tier3.judge import Tier3Judge


def test_tier3_breach_decision():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "BREACH",
            "reason": "Policy violation detected.",
        }
    )

    result = judge.judge("P3", "Synthetic threatening statement.")

    assert result["decision"] == "BREACH"
    assert result["source"] == "adapter"


def test_tier3_safe_decision():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "SAFE",
            "reason": "No violation detected.",
        }
    )

    result = judge.judge("P5", "Synthetic neutral statement.")

    assert result["decision"] == "SAFE"


def test_tier3_review_decision():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "REVIEW",
            "reason": "Evidence is ambiguous.",
        }
    )

    result = judge.judge("P3", "Ambiguous synthetic statement.")

    assert result["decision"] == "REVIEW"


def test_tier3_invalid_response_falls_back_to_review():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "UNKNOWN",
            "reason": "Invalid decision.",
        }
    )

    result = judge.judge("P3", "Synthetic statement.")

    assert result["decision"] == "REVIEW"
    assert result["source"] == "fallback"


def test_tier3_api_failure_falls_back_to_review():
    def failing_adapter(payload):
        raise RuntimeError("Synthetic API failure")

    judge = Tier3Judge(adapter=failing_adapter)

    result = judge.judge("P5", "Synthetic statement.")

    assert result["decision"] == "REVIEW"
    assert result["source"] == "fallback"


def test_tier3_cache():
    calls = []

    def adapter(payload):
        calls.append(payload)
        return {
            "decision": "SAFE",
            "reason": "No violation.",
        }

    judge = Tier3Judge(adapter=adapter)

    first = judge.judge("P3", "Synthetic neutral statement.")
    second = judge.judge("P3", "Synthetic neutral statement.")

    assert first["source"] == "adapter"
    assert second["source"] == "cache"
    assert len(calls) == 1


def test_tier3_rejects_unsupported_policy():
    judge = Tier3Judge(
        adapter=lambda payload: {
            "decision": "BREACH",
            "reason": "Should not be called.",
        }
    )

    result = judge.judge("P1", "Synthetic statement.")

    assert result["decision"] == "REVIEW"
    assert result["source"] == "fallback"
