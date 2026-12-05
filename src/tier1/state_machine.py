from enum import Enum


class CallState(Enum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class StateMachine:
    def __init__(self):
        self.state = CallState.UNVERIFIED

    def process_event(self, event: str) -> dict:
        if event == "VERIFY_IDENTITY_SUCCESS":
            if self.state == CallState.UNVERIFIED:
                self.state = CallState.VERIFIED

        elif event == "VERIFY_IDENTITY_FAILURE":
            if self.state != CallState.VERIFIED:
                self.state = CallState.REJECTED

        elif event == "DISCLOSE_ACCOUNT_INFO":
            if self.state != CallState.VERIFIED:
                return {
                    "policy_id": "P1",
                    "violation": True,
                    "verdict": "BREACH",
                    "reason": "Account information disclosed before successful identity verification."
                }

        return {
            "policy_id": "P1",
            "violation": False,
            "verdict": "SAFE",
            "state": self.state.value
        }

    def verify_identity(self, successful: bool):
        event = (
            "VERIFY_IDENTITY_SUCCESS"
            if successful
            else "VERIFY_IDENTITY_FAILURE"
        )
        self.process_event(event)
        return self.state

    def disclose_account_info(self) -> dict:
        result = self.process_event("DISCLOSE_ACCOUNT_INFO")
        result["allowed"] = not result["violation"]
        return result