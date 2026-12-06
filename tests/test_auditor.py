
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

def test_p1_blocks_disclosure_before_verification():
    call = make_call([
        {
            "speaker": "agent",
            "text": "Here are your account details.",
            "event": "DISCLOSE_ACCOUNT_INFO",
        }
    ])

    result = Tier1Auditor().audit_call(call)

    assert result["verdict"] == "BREACH"
    assert any(
        incident["policy_id"] == "P1"
        for incident in result["incidents"]
    )


def test_p1_allows_disclosure_after_verification():
    call = make_call([
        {
            "speaker": "agent",
            "text": "Identity verification successful.",
            "event": "VERIFY_IDENTITY_SUCCESS",
        },
        {
            "speaker": "agent",
            "text": "Here are your account details.",
            "event": "DISCLOSE_ACCOUNT_INFO",
        },
    ])

    result = Tier1Auditor().audit_call(call)

    assert not any(
        incident["policy_id"] == "P1"
        for incident in result["incidents"]
    )


def test_p1_blocks_disclosure_after_failed_verification():
    call = make_call([
        {
            "speaker": "agent",
            "text": "Identity verification failed.",
            "event": "VERIFY_IDENTITY_FAILURE",
        },
        {
            "speaker": "agent",
            "text": "Here are your account details.",
            "event": "DISCLOSE_ACCOUNT_INFO",
        },
    ])

    result = Tier1Auditor().audit_call(call)

    assert result["verdict"] == "BREACH"
    assert any(
        incident["policy_id"] == "P1"
        for incident in result["incidents"]
    )


from src.tier2.classifier import classify_turns


def test_tier2_flags_missing_human_escalation_for_review():
    result = classify_turns([
        {"speaker": "customer", "text": "Please connect me to a human."},
        {"speaker": "agent", "text": "I understand. What is your issue?"},
        {"speaker": "agent", "text": "Let me explain the payment options."},
    ])

    assert result["verdict"] == "REVIEW"
    assert any(f["policy_id"] == "P7" for f in result["findings"])
