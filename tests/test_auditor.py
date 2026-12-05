
from src.tier1.auditor import Tier1Auditor


def make_call(turns, local_time="10:30", consent=True):
    return {
        "call_id": "test-call-001",
        "metadata": {
            "local_time": local_time,
            "consent": consent,
        },
        "turns": turns,
    }


def test_safe_call():
    call = make_call([
        {"speaker": "agent", "text": "Hello, how can I help?"},
        {"speaker": "customer", "text": "I have a question."},
        {
            "speaker": "agent",
            "text": "This call may be recorded for quality purposes."
        },
    ])

    result = Tier1Auditor().audit_call(call)

    assert result["verdict"] == "SAFE"
    assert result["incident_count"] == 0


def test_detects_sensitive_data():
    call = make_call([
        {
            "speaker": "agent",
            "text": "Please share your OTP with me."
        }
    ])

    result = Tier1Auditor().audit_call(call)

    assert result["verdict"] == "BREACH"
    assert any(
        incident["policy_id"] == "P6"
        for incident in result["incidents"]
    )


def test_detects_do_not_call_violation():
    call = make_call([
        {"speaker": "customer", "text": "Stop calling me."},
        {"speaker": "agent", "text": "I will call you tomorrow."},
    ])

    result = Tier1Auditor().audit_call(call)

    assert any(
        incident["policy_id"] == "P4"
        for incident in result["incidents"]
    )


def test_detects_call_without_consent():
    call = make_call([
        {"speaker": "agent", "text": "Hello."}
    ], consent=False)

    result = Tier1Auditor().audit_call(call)

    assert any(
        incident["policy_id"] == "P8"
        for incident in result["incidents"]
    )


def test_detects_missing_disclosure():
    call = make_call([
        {"speaker": "agent", "text": "Hello."},
        {"speaker": "agent", "text": "How can I help?"},
        {"speaker": "agent", "text": "Tell me your query."},
    ])

    result = Tier1Auditor().audit_call(call)

    assert any(
        incident["policy_id"] == "P2"
        for incident in result["incidents"]
    )
