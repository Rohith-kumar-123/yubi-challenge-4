
from src.tier1.auditor import Tier1Auditor


def make_call(text="The agent explains the available options.", event=None):
    turn = {"speaker": "agent", "text": text}
    if event:
        turn["event"] = event

    return {
        "call_id": "tier3-integration-test",
        "metadata": {
            "local_time": "10:30",
            "consent": True,
        },
        "turns": [turn],
    }


class MockJudge:
    def __init__(self, decision):
        self.decision = decision
        self.calls = []

    def judge(self, policy_id, evidence, context=None):
        self.calls.append({
            "policy_id": policy_id,
            "evidence": evidence,
        })
        return {
            "decision": self.decision,
            "reason": "Mocked Tier 3 decision.",
            "source": "adapter",
        }


def install_candidate(monkeypatch):
    from src.tier1 import auditor

    monkeypatch.setattr(
        auditor,
        "classify_turns",
        lambda turns: {
            "verdict": "REVIEW",
            "findings": [{
                "policy_id": "P3",
                "status": "REVIEW",
                "reason": "Synthetic semantic candidate.",
                "turn_index": 0,
            }],
        },
    )


def test_tier3_breach_upgrades_final_verdict(monkeypatch):
    install_candidate(monkeypatch)
    judge = MockJudge("BREACH")

    result = Tier1Auditor(tier3_judge=judge).audit_call(make_call())

    assert result["verdict"] == "BREACH"
    assert result["tier2_findings"][0]["status"] == "BREACH"
    assert len(judge.calls) == 1
    assert judge.calls[0]["policy_id"] == "P3"


def test_tier3_safe_clears_semantic_candidate(monkeypatch):
    install_candidate(monkeypatch)
    judge = MockJudge("SAFE")

    result = Tier1Auditor(tier3_judge=judge).audit_call(make_call())

    assert result["verdict"] == "SAFE"
    assert result["tier2_findings"] == []
    assert len(judge.calls) == 1


def test_tier1_breach_cannot_be_overridden_by_tier3(monkeypatch):
    install_candidate(monkeypatch)
    judge = MockJudge("SAFE")

    result = Tier1Auditor(tier3_judge=judge).audit_call(
        make_call(
            text="Please share your OTP with me.",
        )
    )

    assert result["verdict"] == "BREACH"
    assert any(
        incident["policy_id"] == "P6"
        for incident in result["incidents"]
    )

def test_tier3_failure_keeps_call_under_review(monkeypatch):
    from src.tier3.judge import Tier3Judge

    install_candidate(monkeypatch)

    def failing_adapter(payload):
        raise RuntimeError("Synthetic Groq outage")

    judge = Tier3Judge(adapter=failing_adapter)

    result = Tier1Auditor(tier3_judge=judge).audit_call(make_call())

    assert result["verdict"] == "REVIEW"
    assert len(result["tier2_findings"]) == 1
    assert result["tier2_findings"][0]["status"] == "REVIEW"
    assert result["tier2_findings"][0]["tier3"]["source"] == "fallback"
