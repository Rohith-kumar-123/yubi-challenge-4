
from src.tier1.call_window import CallWindowGuard


def test_call_inside_window_with_consent():
    guard = CallWindowGuard()

    result = guard.evaluate("10:30", True)

    assert result["verdict"] == "SAFE"
    assert result["violation"] is False


def test_call_outside_window():
    guard = CallWindowGuard()

    result = guard.evaluate("22:15", True)

    assert result["violation"] is True
    assert result["within_window"] is False


def test_call_without_consent():
    guard = CallWindowGuard()

    result = guard.evaluate("10:30", False)

    assert result["violation"] is True
    assert result["consent_valid"] is False


def test_call_outside_window_and_without_consent():
    guard = CallWindowGuard()

    result = guard.evaluate("22:15", False)

    assert result["violation"] is True
    assert result["within_window"] is False
    assert result["consent_valid"] is False


def test_invalid_time_format_is_rejected():
    guard = CallWindowGuard()

    result = guard.evaluate("25:90", True)

    assert result["violation"] is True
    assert result["verdict"] == "BREACH"


def test_custom_calling_window():
    guard = CallWindowGuard(
        start_time="08:00",
        end_time="20:00",
    )

    result = guard.evaluate("19:30", True)

    assert result["verdict"] == "SAFE"
