
import re


# Detect OTP requests or disclosure
OTP_PATTERNS = [
    r"\botp\b",
    r"\bone[- ]time password\b",
    r"\bverification code\b",
    r"\bsix[- ]digit code\b",
]

# Find possible 13–19 digit card numbers, allowing spaces and hyphens
CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"
)


def luhn_check(card_number: str) -> bool:
    """Validate a card number using the Luhn checksum."""
    digits = [int(char) for char in card_number if char.isdigit()]

    if not 13 <= len(digits) <= 19:
        return False

    checksum = 0
    reversed_digits = digits[::-1]

    for index, digit in enumerate(reversed_digits):
        if index % 2 == 1:
            digit *= 2

            if digit > 9:
                digit -= 9

        checksum += digit

    return checksum % 10 == 0


def detect_sensitive_data(text: str) -> dict:
    """Detect OTP references and valid payment-card numbers."""

    otp_detected = any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in OTP_PATTERNS
    )

    card_detected = False

    for match in CARD_PATTERN.finditer(text):
        candidate = match.group()
        digits = re.sub(r"\D", "", candidate)

        if luhn_check(digits):
            card_detected = True
            break

    violation = otp_detected or card_detected

    return {
        "policy_id": "P6",
        "violation": violation,
        "verdict": "BREACH" if violation else "SAFE",
        "otp_detected": otp_detected,
        "card_detected": card_detected,
    }
