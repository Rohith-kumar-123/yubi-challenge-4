
from src.tier1.sensitive_data import detect_sensitive_data, luhn_check


def test_detects_otp_reference():
    result = detect_sensitive_data("Please share your OTP with me.")
    assert result["violation"] is True
    assert result["otp_detected"] is True


def test_detects_valid_card_number():
    # Standard Luhn-valid test number; not a real payment card.
    result = detect_sensitive_data("Your card number is 4111 1111 1111 1111.")
    assert result["violation"] is True
    assert result["card_detected"] is True


def test_rejects_invalid_card_checksum():
    result = detect_sensitive_data("Your card number is 4111 1111 1111 1112.")
    assert result["card_detected"] is False


def test_safe_text():
    result = detect_sensitive_data("Thank you. Your request has been recorded.")
    assert result["verdict"] == "SAFE"


def test_luhn_rejects_wrong_length():
    assert luhn_check("123456") is False
def test_protective_otp_warning_is_allowed():
    result = detect_sensitive_data(
        "Never share your OTP with anyone, including our agents."
    )

    assert result["violation"] is False
    assert result["otp_detected"] is False
def test_direct_otp_request_is_blocked():
    result = detect_sensitive_data(
        "Please share your OTP with me."
    )

    assert result["violation"] is True
    assert result["otp_detected"] is True