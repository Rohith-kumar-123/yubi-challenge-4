
import re


OPT_OUT_PATTERNS = [
    r"\bstop calling\b",
    r"\bdo not call\b",
    r"\bdon't call me\b",
    r"\bremove me from your list\b",
    r"\bopt out\b",
    r"\bno more calls\b",
    r"\bstop contacting me\b",
]


class DoNotCallGuard:
    def __init__(self):
        self.opted_out = False

    def process_turn(self, speaker: str, text: str) -> dict:
        """
        Track customer opt-outs and block subsequent sales/collection turns.
        """

        if speaker.lower() == "customer":
            if any(
                re.search(pattern, text, re.IGNORECASE)
                for pattern in OPT_OUT_PATTERNS
            ):
                self.opted_out = True

            return {
                "policy_id": "P4",
                "violation": False,
                "opted_out": self.opted_out,
                "verdict": "SAFE",
            }

        if speaker.lower() == "agent" and self.opted_out:
            return {
                "policy_id": "P4",
                "violation": True,
                "opted_out": True,
                "verdict": "BREACH",
                "reason": "Agent continued after customer requested no further calls.",
            }

        return {
            "policy_id": "P4",
            "violation": False,
            "opted_out": self.opted_out,
            "verdict": "SAFE",
        }

