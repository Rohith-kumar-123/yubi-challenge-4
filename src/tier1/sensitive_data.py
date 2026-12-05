
import re


OTP_PATTERNS = [
    r"\botp\b",
    r"\bone[- ]time password\b",
    r"\bverification code\b",
    r"\bsix[- ]digit code\b",
]

# Language indicating that the agent is requesting or collecting a code.
OTP_REQUEST_PATTERNS = [
    r"\bshare\b",
    r"\btell me\b",
    r"\bprovide\b",
    r"\bsend me\b",
    r"\bread out\b",
    r"\bconfirm\b",
    r"\bwhat is\b",
    r"\benter\b",
]

# Protective statements that explicitly tell customers not to disclose codes.
OTP_SAFE_PATTERNS = [
    r"\bnever share\b",
    r"\bdo not share\b",
    r"\bdon't share\b",
    r"\bnever disclose\b",
    r"\bdo not disclose\b",
    r"\bdon't disclose\b",
    r"\bshould not share\b",
    r"\bmust not share\b",
]


CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"
)


def luhn_check(card_number: str) -> bool:
    digits = [int(char) for char in card_number if char.isdigit()]

    if not 13 <= len(digits) <= 19:
        return False

    checksum = 0

    for index, digit in enumerate(digits[::-1]):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit

    return checksum % 10 == 0


def detect_sensitive_data(text: str) -> dict:
    normalized = text.lower()

    otp_mentioned = any(
        re.search(pattern, normalized)
        for pattern in OTP_PATTERNS
    )

    safe_warning = any(
        re.search(pattern, normalized)
        for pattern in OTP_SAFE_PATTERNS
    )

    otp_request = any(
        re.search(pattern, normalized)
        for pattern in OTP_REQUEST_PATTERNS
    )

    otp_detected = otp_mentioned and otp_request and not safe_warning

    card_detected = False

    for match in CARD_PATTERN.finditer(text):
        digits = re.sub(r"\D", "", match.group())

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
