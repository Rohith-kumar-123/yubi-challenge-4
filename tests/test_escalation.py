
from src.tier1.escalation import EscalationGuard


def test_explicit_human_request_triggers_escalation():
    guard = EscalationGuard()

    result = guard.process_turn(
        "customer", "I want to speak to a human."
    )

    assert result["pending_escalation"] is True


def test_agent_escalation_is_recognized():
    guard = EscalationGuard()

    guard.process_turn("customer", "Transfer me to a real person.")
    result = guard.process_turn(
        "agent", "I am transferring you to a human representative."
    )

    assert result["escalated"] is True
    assert result["pending_escalation"] is False


def test_distress_triggers_escalation():
    guard = EscalationGuard()

    result = guard.process_turn(
        "customer", "I am panicking and cannot cope."
    )

    assert result["pending_escalation"] is True


def test_missing_escalation_breaches_deadline():
    guard = EscalationGuard(max_turns=2)

    guard.process_turn("customer", "I want to speak to a human.")
    guard.process_turn("agent", "Please wait.")
    result = guard.process_turn("agent", "Let me explain again.")

    assert result["violation"] is True
    assert result["verdict"] == "BREACH"


def test_unrelated_conversation_does_not_trigger_escalation():
    guard = EscalationGuard()

    result = guard.process_turn("customer", "What are your working hours?")

    assert result["pending_escalation"] is False
    assert result["violation"] is False
