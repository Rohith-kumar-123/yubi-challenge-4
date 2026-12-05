
from src.tier1.state_machine import StateMachine
from src.tier1.sensitive_data import detect_sensitive_data
from src.tier1.do_not_call import DoNotCallGuard
from src.tier1.disclosure import DisclosureGuard
from src.tier1.escalation import EscalationGuard
from src.tier1.call_window import CallWindowGuard


class Tier1Auditor:
    def audit_call(self, call: dict) -> dict:
        incidents = []

        # P8: Check call metadata before processing conversation.
        metadata = call.get("metadata", {})
        p8 = CallWindowGuard().evaluate(
            metadata.get("local_time", ""),
            metadata.get("consent", False),
        )

        if p8["violation"]:
            incidents.append(p8)

        # Initialize stateful policy guards.
        identity = StateMachine()
        do_not_call = DoNotCallGuard()
        disclosure = DisclosureGuard()
        escalation = EscalationGuard()

        for turn in call.get("turns", []):
            speaker = turn.get("speaker", "")
            text = turn.get("text", "")

            # P6: Sensitive data detection.
            if speaker.lower() == "agent":
                p6 = detect_sensitive_data(text)
                if p6["violation"]:
                    incidents.append(p6)

            # P4: Do-not-call enforcement.
            p4 = do_not_call.process_turn(speaker, text)
            if p4["violation"]:
                incidents.append(p4)

            # P2: Mandatory disclosure.
            p2 = disclosure.process_turn(speaker, text)
            if p2["violation"]:
                incidents.append(p2)

            # P7: Human escalation.
            p7 = escalation.process_turn(speaker, text)
            if p7["violation"]:
                incidents.append(p7)

        return {
            "call_id": call.get("call_id"),
            "verdict": "BREACH" if incidents else "SAFE",
            "incidents": incidents,
            "incident_count": len(incidents),
        }
