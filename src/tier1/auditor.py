
import os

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
        self.tier3_judge = (
            tier3_judge if tier3_judge is not None else Tier3Judge()
        )

    def audit_call(self, call: dict) -> dict:
        incidents = []
        tier3_decisions = []
        metadata = call.get("metadata", {})
        turns = call.get("turns", [])

        # Tier 1: call-window and consent invariant (P8).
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

        # Tier 1: deterministic checks over each turn.
        for turn_index, turn in enumerate(turns):
            speaker = str(turn.get("speaker", ""))
            text = str(turn.get("text", ""))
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

        # Tier 2: semantic and conversational screening.
        tier2_result = classify_turns(turns)

        warning_policy_ids = {"P2", "P7"}

        for item in incidents:
            if item["policy_id"] in warning_policy_ids:
                item["verdict"] = "WARNING"
                item["severity"] = "WARNING"

        # Avoid duplicate Tier 1 and Tier 2 findings for the same policy.
        tier1_policy_ids = {
            item["policy_id"] for item in incidents
        }

        tier2_findings = [
            item.copy()
            for item in tier2_result.get("findings", [])
            if item["policy_id"] not in tier1_policy_ids
        ]

        # Preserve the original Tier 2 candidates for evaluation.
        tier2_candidates = [
            item.copy() for item in tier2_findings
        ]

        # Tier 3:
        # Normal mode adjudicates only Tier 2 P3/P5 candidates.
        # Held-out full-scan mode sends all agent utterances to Groq
        # for P3 and P5, even when Tier 2 did not identify a candidate.
        full_scan = (
            os.getenv("VOICEINTEGRITY_TIER3_FULL_SCAN", "0") == "1"
        )

        agent_utterances = [
            {
                "turn_index": index,
                "text": str(turn.get("text", "")),
            }
            for index, turn in enumerate(turns)
            if str(turn.get("speaker", "")).lower() == "agent"
            and str(turn.get("text", "")).strip()
        ]

        for policy_id in ("P3", "P5"):
            candidates = [
                item for item in tier2_findings
                if item["policy_id"] == policy_id
            ]

            if not candidates and not full_scan:
                continue

            if not agent_utterances:
                continue

            evidence = "\n".join(
                f"Agent turn {item['turn_index']}: {item['text']}"
                for item in agent_utterances
            )

            result = self.tier3_judge.judge(
                policy_id=policy_id,
                evidence=evidence,
                context={
                    "call_id": call.get("call_id"),
                    "agent_utterances": agent_utterances,
                },
            )

            decision = result.get("decision", "REVIEW")
            if decision not in {"BREACH", "SAFE", "REVIEW"}:
                decision = "REVIEW"

            reason = result.get(
                "reason",
                "Tier 3 did not provide a reason.",
            )

            tier3_decisions.append({
                "policy_id": policy_id,
                "decision": decision,
                "reason": reason,
                "source": result.get("source", "unknown"),
            })

            if candidates:
                # Update existing findings rather than adding duplicates.
                if decision == "SAFE":
                    tier2_findings = [
                        item for item in tier2_findings
                        if not (
                            item["policy_id"] == policy_id
                        )
                    ]
                else:
                    for finding in candidates:
                        finding["status"] = decision
                        finding["tier3"] = result
                        finding["reason"] = (
                            f"{finding.get('reason', '')} "
                            f"Tier 3: {reason}"
                        )

            elif full_scan and decision in {"BREACH", "REVIEW"}:
                # Full-scan finding: Tier 2 had no candidate, but
                # Tier 3 independently identified a concern.
                tier2_findings.append({
                    "policy_id": policy_id,
                    "status": decision,
                    "reason": f"Tier 3 full scan: {reason}",
                    "tier3": result,
                    "turn_index": None,
                })

        # Final verdict: deterministic breaches take precedence.
        breach_incidents = [
            item for item in incidents
            if item["policy_id"] not in warning_policy_ids
        ]

        warning_incidents = [
            item for item in incidents
            if item["policy_id"] in warning_policy_ids
        ]

        has_tier2_breach = any(
            item.get("status") == "BREACH"
            for item in tier2_findings
        )

        has_tier2_review = any(
            item.get("status") == "REVIEW"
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
            "tier2_candidates": tier2_candidates,
            "tier2_findings": tier2_findings,
            "tier3_decisions": tier3_decisions,
        }
