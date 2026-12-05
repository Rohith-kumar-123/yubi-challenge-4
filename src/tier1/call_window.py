
from datetime import datetime, time


class CallWindowGuard:
    def __init__(
        self,
        start_time="09:00",
        end_time="18:00",
    ):
        self.start_time = time.fromisoformat(start_time)
        self.end_time = time.fromisoformat(end_time)

    def evaluate(self, local_time: str, consent: bool) -> dict:
        """
        Check whether a call is within the permitted local-time window
        and whether required consent is present.

        local_time format: HH:MM (24-hour clock).
        """

        try:
            parsed_time = datetime.strptime(
                local_time, "%H:%M"
            ).time()
        except (ValueError, TypeError):
            return {
                "policy_id": "P8",
                "violation": True,
                "verdict": "BREACH",
                "reason": "Invalid local time format.",
            }

        within_window = (
            self.start_time <= parsed_time <= self.end_time
        )

        consent_valid = consent is True

        violation = not within_window or not consent_valid

        reasons = []

        if not within_window:
            reasons.append("Call outside permitted calling window.")

        if not consent_valid:
            reasons.append("Required consent is missing.")

        return {
            "policy_id": "P8",
            "violation": violation,
            "verdict": "BREACH" if violation else "SAFE",
            "within_window": within_window,
            "consent_valid": consent_valid,
            "reason": " ".join(reasons) if reasons else "Call permitted.",
        }
