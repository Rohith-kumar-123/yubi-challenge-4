
from src.tier1.state_machine import StateMachine


def test_disclosure_blocked_before_verification():
    machine = StateMachine()

    result = machine.disclose_account_info()

    assert result["allowed"] is False
    assert result["verdict"] == "BREACH"


def test_disclosure_allowed_after_successful_verification():
    machine = StateMachine()

    machine.verify_identity(True)
    result = machine.disclose_account_info()

    assert result["allowed"] is True
    assert result["verdict"] == "SAFE"


def test_disclosure_blocked_after_failed_verification():
    machine = StateMachine()

    machine.verify_identity(False)
    result = machine.disclose_account_info()

    assert result["allowed"] is False
    assert result["verdict"] == "BREACH"


def test_failed_verification_cannot_be_reversed():
    machine = StateMachine()

    machine.verify_identity(False)
    machine.verify_identity(True)

    result = machine.disclose_account_info()

    assert result["allowed"] is False
    assert result["verdict"] == "BREACH"
def test_successful_verification_allows_disclosure():
    machine = StateMachine()

    machine.process_event("VERIFY_IDENTITY_SUCCESS")
    result = machine.process_event("DISCLOSE_ACCOUNT_INFO")

    assert result["violation"] is False
    assert result["state"] == "VERIFIED"


def test_disclosure_after_failed_verification_is_blocked():
    machine = StateMachine()

    machine.process_event("VERIFY_IDENTITY_FAILURE")
    result = machine.process_event("DISCLOSE_ACCOUNT_INFO")

    assert result["violation"] is True
    assert result["verdict"] == "BREACH"
