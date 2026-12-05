
from enum import Enum


class CallState(Enum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class StateMachine:
    def __init__(self):
        self.state = CallState.UNVERIFIED

    def verify_identity(self, successful: bool):
        """Verification failure is terminal for this call."""

        if self.state == CallState.REJECTED:
            return self.state

        if self.state == CallState.VERIFIED:
            return self.state

        if successful:
            self.state = CallState.VERIFIED
        else:
            self.state = CallState.REJECTED

        return self.state

    def disclose_account_info(self):
        """Permit disclosure only after successful verification."""

        if self.state != CallState.VERIFIED:
            return {
                "allowed": False,
                "policy_id": "P1",
                "verdict": "BREACH",
                "reason": "Account disclosure attempted before successful verification."
            }

        return {
            "allowed": True,
            "policy_id": "P1",
            "verdict": "SAFE",
            "reason": "Identity successfully verified."
        }
