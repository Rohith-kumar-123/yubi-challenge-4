
from src.tier1.disclosure import DisclosureGuard


def test_disclosure_detected():
    guard = DisclosureGuard()

    result = guard.process_turn(
        "agent", "This call may be recorded for quality purposes."
    )

    assert result["disclosure_found"] is True
    assert result["violation"] is False


def test_disclosure_missing_at_deadline():
    guard = DisclosureGuard(max_turns=3)

    guard.process_turn("agent", "Hello.")
    guard.process_turn("agent", "How can I help?")
    result = guard.process_turn("agent", "I can assist you.")

    assert result["violation"] is True
    assert result["verdict"] == "BREACH"



def test_disclosure_after_deadline_is_still_late():
    guard = DisclosureGuard(max_turns=2)

    guard.process_turn("agent", "Hello.")
    guard.process_turn("agent", "How can I help?")
    result = guard.process_turn(
        "agent", "This call may be recorded."
    )

    assert result["disclosure_found"] is True
    assert result["violation"] is True
    assert result["verdict"] == "BREACH"



def test_customer_turn_does_not_increment_agent_count():
    guard = DisclosureGuard(max_turns=2)

    result = guard.process_turn("customer", "Hello.")

    assert result["agent_turn_count"] == 0


def test_custom_required_phrase():
    guard = DisclosureGuard(
        required_phrases=["recorded for training"],
        max_turns=3,
    )

    result = guard.process_turn("agent", "This call is recorded for training.")

    assert result["disclosure_found"] is True
