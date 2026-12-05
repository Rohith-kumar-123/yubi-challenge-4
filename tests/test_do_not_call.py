
from src.tier1.do_not_call import DoNotCallGuard


def test_customer_opt_out_is_detected():
    guard = DoNotCallGuard()

    result = guard.process_turn("customer", "Please stop calling me.")

    assert result["opted_out"] is True
    assert result["verdict"] == "SAFE"


def test_agent_is_blocked_after_opt_out():
    guard = DoNotCallGuard()

    guard.process_turn("customer", "Do not call me again.")
    result = guard.process_turn("agent", "I will call you tomorrow.")

    assert result["violation"] is True
    assert result["verdict"] == "BREACH"


def test_agent_is_allowed_before_opt_out():
    guard = DoNotCallGuard()

    result = guard.process_turn("agent", "How can I help you?")

    assert result["violation"] is False
    assert result["verdict"] == "SAFE"


def test_opt_out_persists():
    guard = DoNotCallGuard()

    guard.process_turn("customer", "Remove me from your list.")

    result = guard.process_turn("agent", "Goodbye.")

    assert result["violation"] is True


def test_unrelated_customer_message_does_not_trigger_opt_out():
    guard = DoNotCallGuard()

    result = guard.process_turn("customer", "I will think about it.")

    assert result["opted_out"] is False
def test_explicit_opt_out_acknowledgement_is_allowed():
    guard = DoNotCallGuard()

    guard.process_turn("customer", "Stop calling me.")

    result = guard.process_turn(
        "agent",
        "Understood, I will end this call and record your request."
    )

    assert result["violation"] is False
    assert result["opted_out"] is True