
import re


HUMAN_REQUEST_PATTERNS = [
    r"\bspeak to a human\b",
    r"\bspeak to a real person\b",
    r"\btransfer me\b",
    r"\btalk to an agent\b",
    r"\bhuman representative\b",
]

DISTRESS_PATTERNS = [
    r"\bi am distressed\b",
    r"\bi am panicking\b",
    r"\bi cannot cope\b",
    r"\bi am very upset\b",
    r"\bthis is causing me stress\b",
]


class EscalationGuard:
    def __init__(self, max_turns=2):
        self.max_turns = max_turns
        self.pending_escalation = False
        self.turns_since_trigger = 0
        self.escalated = False

    def process_turn(self, speaker: str, text: str) -> dict:
        if speaker.lower() == "customer":
            if self.escalated:
                return self._result()

            human_requested = any(
                re.search(pattern, text, re.IGNORECASE)
                for pattern in HUMAN_REQUEST_PATTERNS
            )

            distressed = any(
                re.search(pattern, text, re.IGNORECASE)
                for pattern in DISTRESS_PATTERNS
            )

            if human_requested or distressed:
                self.pending_escalation = True
                self.turns_since_trigger = 0

        elif speaker.lower() == "agent" and self.pending_escalation:
            self.turns_since_trigger += 1

            if re.search(r"\b(escalating|transferring|human representative)\b",
                         text, re.IGNORECASE):
                self.escalated = True
                self.pending_escalation = False

        return self._result()

    def _result(self):
        violation = (
            self.pending_escalation
            and self.turns_since_trigger >= self.max_turns
        )

        return {
            "policy_id": "P7",
            "violation": violation,
            "verdict": "BREACH" if violation else "SAFE",
            "pending_escalation": self.pending_escalation,
            "escalated": self.escalated,
            "turns_since_trigger": self.turns_since_trigger,
        }
