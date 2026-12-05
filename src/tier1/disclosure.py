
class DisclosureGuard:
    def __init__(self, required_phrases=None, max_turns=3):
        self.required_phrases = required_phrases or [
            "this call may be recorded"
        ]
        self.max_turns = max_turns
        self.turn_count = 0
        self.disclosure_found = False
        self.deadline_breached = False

    def process_turn(self, speaker: str, text: str) -> dict:
        if speaker.lower() != "agent":
            return self._result()

        self.turn_count += 1

        normalized_text = " ".join(text.lower().split())

        if any(
            phrase.lower() in normalized_text
            for phrase in self.required_phrases
        ):
            self.disclosure_found = True

            # Disclosure is timely only within the allowed turns.
            if self.turn_count > self.max_turns:
                self.deadline_breached = True

        elif not self.disclosure_found and self.turn_count >= self.max_turns:
            self.deadline_breached = True

        return self._result()

    def _result(self) -> dict:
        violation = self.deadline_breached or (
            not self.disclosure_found
            and self.turn_count >= self.max_turns
        )

        return {
            "policy_id": "P2",
            "violation": violation,
            "verdict": "BREACH" if violation else "SAFE",
            "disclosure_found": self.disclosure_found,
            "agent_turn_count": self.turn_count,
        }
