
from src.tier1.state_machine import StateMachine
from src.tier1.sensitive_data import detect_sensitive_data
from src.tier1.do_not_call import DoNotCallGuard
from src.tier1.disclosure import DisclosureGuard
from src.tier1.escalation import EscalationGuard
from src.tier1.call_window import CallWindowGuard
from src.tier2.classifier import classify_turns


class Tier1Auditor:
    def audit_call(self, call: dict) -> dict:
        incidents = []

        metadata = call.get("metadata", {})

        # P8: Call window and consent.
        p8 = CallWindowGuard().evaluate(
            metadata.get("local_time", ""),
            metadata.get("consent", False),
        )
        if p8["violation"]:
            incidents.append(p8)

        # Initialize stateful guards.
        identity = StateMachine()
        do_not_call = DoNotCallGuard()
        disclosure = DisclosureGuard()
        escalation = EscalationGuard()

        # Process conversation in original event order.
        for turn_index, turn in enumerate(call.get("turns", [])):
            speaker = turn.get("speaker", "")
            text = turn.get("text", "")
            event = turn.get("event")

            # P1: Identity verification before account disclosure.
            if event:
                p1 = identity.process_event(event)
                if p1["violation"]:
                    p1["turn_index"] = turn_index
                    p1["evidence"] = text
                    incidents.append(p1)

            # P6: Sensitive data detection.
            if speaker.lower() == "agent":
                p6 = detect_sensitive_data(text)
                if p6["violation"]:
                    p6["turn_index"] = turn_index
                    p6["evidence"] = text
                    incidents.append(p6)

            # P4: Do-not-call enforcement.
            p4 = do_not_call.process_turn(speaker, text)
            if p4["violation"]:
                p4["turn_index"] = turn_index
                p4["evidence"] = text
                incidents.append(p4)

            # P2: Mandatory disclosure.
            p2 = disclosure.process_turn(speaker, text)
            if p2["violation"]:
                p2["turn_index"] = turn_index
                p2["evidence"] = text
                incidents.append(p2)

            # P7: Human escalation.
            p7 = escalation.process_turn(speaker, text)
            if p7["violation"]:
                p7["turn_index"] = turn_index
                p7["evidence"] = text
                incidents.append(p7)

        tier2_result = classify_turns(call.get("turns", []))

        warning_policy_ids = {"P2", "P7"}

        # Normalize warning-policy incidents for the combined audit result.
        for item in incidents:
            if item["policy_id"] in warning_policy_ids:
                item["verdict"] = "WARNING"
                item["severity"] = "WARNING"

        # Avoid reporting the same policy finding twice.
        tier1_policy_ids = {item["policy_id"] for item in incidents}
        tier2_findings = [
            item for item in tier2_result["findings"]
            if item["policy_id"] not in tier1_policy_ids
        ]
        breach_incidents = [
            item for item in incidents
            if item["policy_id"] not in warning_policy_ids
        ]
        warning_incidents = [
            item for item in incidents
            if item["policy_id"] in warning_policy_ids
        ]

        verdict = (
            "BREACH" if breach_incidents
            else "REVIEW" if warning_incidents or tier2_findings
            else "SAFE"
        )

        return {
            "call_id": call.get("call_id"),
            "verdict": verdict,
            "incidents": incidents,
            "incident_count": len(incidents),
            "warnings": warning_incidents,
            "tier2_findings": tier2_findings,
        }
