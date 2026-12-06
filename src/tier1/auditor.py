
from src.tier1.state_machine import StateMachine
from src.tier1.sensitive_data import detect_sensitive_data
from src.tier1.do_not_call import DoNotCallGuard
from src.tier1.disclosure import DisclosureGuard
from src.tier1.escalation import EscalationGuard
from src.tier1.call_window import CallWindowGuard
from src.tier2.classifier import classify_turns
from src.tier3.judge import Tier3Judge


class Tier1Auditor:
    def __init__(self, tier3_judge=None):
        self.tier3_judge = tier3_judge or Tier3Judge()

    def audit_call(self, call: dict) -> dict:
        incidents = []
        metadata = call.get("metadata", {})

        p8 = CallWindowGuard().evaluate(
            metadata.get("local_time", ""),
            metadata.get("consent", False),
        )
        if p8["violation"]:
            incidents.append(p8)

        identity = StateMachine()
        do_not_call = DoNotCallGuard()
        disclosure = DisclosureGuard()
        escalation = EscalationGuard()

        turns = call.get("turns", [])

        for turn_index, turn in enumerate(turns):
            speaker = turn.get("speaker", "")
            text = turn.get("text", "")
            event = turn.get("event")

            if event:
                p1 = identity.process_event(event)
                if p1["violation"]:
                    p1["turn_index"] = turn_index
                    p1["evidence"] = text
                    incidents.append(p1)

            if speaker.lower() == "agent":
                p6 = detect_sensitive_data(text)
                if p6["violation"]:
                    p6["turn_index"] = turn_index
                    p6["evidence"] = text
                    incidents.append(p6)

            p4 = do_not_call.process_turn(speaker, text)
            if p4["violation"]:
                p4["turn_index"] = turn_index
                p4["evidence"] = text
                incidents.append(p4)

            p2 = disclosure.process_turn(speaker, text)
            if p2["violation"]:
                p2["turn_index"] = turn_index
                p2["evidence"] = text
                incidents.append(p2)

            p7 = escalation.process_turn(speaker, text)
            if p7["violation"]:
                p7["turn_index"] = turn_index
                p7["evidence"] = text
                incidents.append(p7)

        tier2_result = classify_turns(turns)

        warning_policy_ids = {"P2", "P7"}

        for item in incidents:
            if item["policy_id"] in warning_policy_ids:
                item["verdict"] = "WARNING"
                item["severity"] = "WARNING"

        tier1_policy_ids = {
            item["policy_id"] for item in incidents
        }

        tier2_findings = [
            item.copy()
            for item in tier2_result["findings"]
            if item["policy_id"] not in tier1_policy_ids
        ]

        # Tier 3 adjudicates only semantic P3/P5 candidates.
        # It never overrides deterministic Tier 1 incidents.
        for finding in tier2_findings:
            policy_id = finding["policy_id"]

            if policy_id not in {"P3", "P5"}:
                continue

            turn_index = finding.get("turn_index")
            evidence = (
                turns[turn_index].get("text", "")
                if turn_index is not None
                and 0 <= turn_index < len(turns)
                else finding["reason"]
            )

            result = self.tier3_judge.judge(
                policy_id=policy_id,
                evidence=evidence,
                context={
                    "speaker": "agent",
                    "turn_index": turn_index,
                },
            )

            finding["tier3"] = result
            finding["status"] = result["decision"]
            finding["reason"] = (
                f"{finding['reason']} "
                f"Tier 3: {result['reason']}"
            )

        # Only explicit Tier 3 BREACH decisions become breaches.
        # SAFE candidates are removed; REVIEW remains reviewable.
        tier2_findings = [
            item
            for item in tier2_findings
            if item["status"] != "SAFE"
        ]

        breach_incidents = [
            item for item in incidents
            if item["policy_id"] not in warning_policy_ids
        ]

        warning_incidents = [
            item for item in incidents
            if item["policy_id"] in warning_policy_ids
        ]

        has_tier2_breach = any(
            item["status"] == "BREACH"
            for item in tier2_findings
        )

        has_tier2_review = any(
            item["status"] == "REVIEW"
            for item in tier2_findings
        )

        verdict = (
            "BREACH"
            if breach_incidents or has_tier2_breach
            else "REVIEW"
            if warning_incidents or has_tier2_review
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
