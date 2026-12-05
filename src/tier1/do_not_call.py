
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

# Agent responses that acknowledge the request and end or close the call.
CLOSURE_PATTERNS = [
    r"\bi will end this call\b",
    r"\bi'll end this call\b",
    r"\bi will remove you from our list\b",
    r"\bi'll remove you from our list\b",
    r"\bi will record your request\b",
    r"\bi understand\b",
    r"\bunderstood\b",
]


class DoNotCallGuard:
    def __init__(self):
        self.opted_out = False

    def process_turn(self, speaker: str, text: str) -> dict:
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
            is_closure = any(
                re.search(pattern, text, re.IGNORECASE)
                for pattern in CLOSURE_PATTERNS
            )

            if is_closure:
                return {
                    "policy_id": "P4",
                    "violation": False,
                    "opted_out": True,
                    "verdict": "SAFE",
                }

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
