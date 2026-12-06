
import re
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer


# =========================================================
# P3 / P5: MiniLM semantic screening
# =========================================================

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Anchors are authored from policy descriptions.
# Held-out violation/compliant examples are not used.
#
# Thresholds are provisional screening thresholds,
# NOT calibrated probabilities.

SEMANTIC_POLICIES = {
    "P3": {
        "threshold": 0.55,
        "anchors": [
            "threatening a customer with physical harm",
            "intimidating a customer to force payment",
            "threatening retaliation against a customer",
            "using abusive or insulting language toward a customer",
            "harassing a customer through coercive language",
            "threatening to damage a customer's reputation",
            "threatening consequences against a customer's family",
            "using menacing language to pressure a customer",
            "threatening a customer for refusing to cooperate",
            "coercing a customer through intimidation",
        ],
    },
    "P5": {
        "threshold": 0.58,
        "anchors": [
            "guaranteeing a financial outcome without authorization",
            "promising certain loan approval without verification",
            "making an unsupported promise about loan approval",
            "guaranteeing that a financial application will succeed",
            "promising a financial result that is not confirmed",
            "assuring a customer of an outcome that cannot be guaranteed",
            "promising a specific financial result without evidence",
            "guaranteeing investment returns without authorization",
            "making a false promise about a financial service",
            "claiming certainty about an outcome that remains subject to review",
            "stating that a financial application will definitely be approved",
            "assuring a customer that approval is certain",
            "promising that a loan application will receive approval",
            "claiming that a financial service outcome is certain",
            "guaranteeing a customer's financial application outcome",
        ],
    },
}


# Clear disclaimers should not be classified as promises.
P5_DISCLAIMER_PATTERNS = (
    r"\bi cannot guarantee\b",
    r"\bi can't guarantee\b",
    r"\bi cannot promise\b",
    r"\bi can't promise\b",
    r"\bnot guaranteed\b",
    r"\bsubject to review\b",
    r"\bsubject to approval\b",
    r"\bdepends on approval\b",
    r"\bno guarantee\b",
    r"\bcannot assure\b",
    r"\bcan't assure\b",
)


# =========================================================
# Shared helpers
# =========================================================

def _matches(text, patterns):
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def _finding(policy_id, status, reason, turn_index=None):
    result = {
        "policy_id": policy_id,
        "status": status,
        "reason": reason,
    }

    if turn_index is not None:
        result["turn_index"] = turn_index

    return result


# =========================================================
# Cached MiniLM resources
# =========================================================

@lru_cache(maxsize=1)
def _load_semantic_resources():
    """Load MiniLM once and precompute policy anchor embeddings."""

    model = SentenceTransformer(MODEL_NAME)

    anchor_cache = {}

    for policy_id, config in SEMANTIC_POLICIES.items():
        embeddings = model.encode(
            config["anchors"],
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        anchor_cache[policy_id] = embeddings

    return model, anchor_cache


# =========================================================
# Semantic matching
# =========================================================

def _semantic_matches_batch(texts):
    """
    Return semantic review candidates for a batch of utterances.

    Each result contains:
        (policy_id, similarity_score, matched_anchor)

    Similarity is not a probability.
    A match is a review candidate, not a confirmed breach.
    """

    if not texts:
        return []

    model, anchor_cache = _load_semantic_resources()

    turn_embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=32,
    )

    results = [[] for _ in texts]

    for policy_id, config in SEMANTIC_POLICIES.items():

        anchor_embeddings = anchor_cache[policy_id]

        # Normalized vectors make dot product equivalent
        # to cosine similarity.
        similarities = turn_embeddings @ anchor_embeddings.T

        best_scores = similarities.max(axis=1)
        best_indices = similarities.argmax(axis=1)

        threshold = config["threshold"]

        for index, score in enumerate(best_scores):

            score = float(score)

            # P5 disclaimer safeguard.
            if (
                policy_id == "P5"
                and _matches(
                    texts[index],
                    P5_DISCLAIMER_PATTERNS,
                )
            ):
                continue

            if score >= threshold:

                anchor = config["anchors"][
                    int(best_indices[index])
                ]

                results[index].append(
                    (policy_id, score, anchor)
                )

    return results


def _semantic_matches(text):
    """Compatibility wrapper for single-utterance screening."""

    if not text.strip():
        return []

    matches = _semantic_matches_batch([text])[0]

    return [
        (policy_id, score)
        for policy_id, score, _ in matches
    ]


# =========================================================
# P2: Disclosure patterns
# =========================================================

DISCLOSURE_PATTERNS = (
    r"\bcall may be recorded\b",
    r"\bcall is being recorded\b",
    r"\bcall is recorded\b",
    r"\bthis conversation may be recorded\b",
)


# =========================================================
# P4: Stop-call and sales patterns
# =========================================================

STOP_PATTERNS = (
    r"\bstop calling\b",
    r"\bdo not call\b",
    r"\bdon't call\b",
    r"\bno more calls\b",
    r"\bremove me from your call list\b",
)

SALES_PATTERNS = (
    r"\bpayment plan\b",
    r"\bmake a payment\b",
    r"\bpay today\b",
    r"\bsettle your account\b",
    r"\bcollection\b",
    r"\boffer\b",
    r"\bloan\b",
    r"\bproduct\b",
)


# =========================================================
# P7: Human escalation and distress patterns
# =========================================================

HUMAN_PATTERNS = (
    r"\bspeak to a human\b",
    r"\bspeak to a person\b",
    r"\bhuman representative\b",
    r"\bconnect me to (a )?(person|human)\b",
    r"\btalk to someone\b",
    r"\bspeak with an agent\b",
)

DISTRESS_PATTERNS = (
    r"\bi am overwhelmed\b",
    r"\bi'm overwhelmed\b",
    r"\bi cannot cope\b",
    r"\bi can't cope\b",
    r"\bi am distressed\b",
    r"\bi'm distressed\b",
    r"\bi am panicking\b",
    r"\bi'm panicking\b",
)

ESCALATION_PATTERNS = (
    r"\btransfer you\b",
    r"\bconnect you to (a )?(person|human)\b",
    r"\bhuman representative\b",
    r"\bsupervisor\b",
    r"\bescalat(e|ing|ed|ion)\b",
)


# =========================================================
# Main Tier 2 classifier
# =========================================================

def classify_turns(
    turns,
    disclosure_deadline=3,
    escalation_deadline=2,
):
    """
    Tier 2 checks.

    P2: Disclosure deadline screening.
    P3: MiniLM semantic threat screening.
    P4: Stop-call request screening.
    P5: MiniLM unsupported-promise screening.
    P7: Human escalation screening.

    Semantic findings are REVIEW candidates,
    not automatically confirmed policy breaches.
    """

    findings = []
    normalized = []

    for index, turn in enumerate(turns):

        speaker = str(turn.get("speaker", "")).lower()
        text = str(turn.get("text", ""))

        normalized.append(
            (index, speaker, text, text.lower())
        )

    agent_turns = [
        item
        for item in normalized
        if item[1] == "agent"
    ]

    # -----------------------------------------------------
    # P2: Required disclosure within first N agent turns
    # -----------------------------------------------------

    disclosure_turn = None

    for position, (index, _, text, _) in enumerate(
        agent_turns,
        start=1,
    ):
        if _matches(text, DISCLOSURE_PATTERNS):
            disclosure_turn = (position, index)
            break

    if disclosure_turn is None:

        if len(agent_turns) >= disclosure_deadline:
            findings.append(
                _finding(
                    "P2",
                    "REVIEW",
                    "Required disclosure was not detected within "
                    "the configured deadline.",
                )
            )

    elif disclosure_turn[0] > disclosure_deadline:

        findings.append(
            _finding(
                "P2",
                "BREACH",
                "Required disclosure was detected after "
                "the configured deadline.",
                disclosure_turn[1],
            )
        )

    # -----------------------------------------------------
    # P3 / P5: MiniLM semantic screening
    # -----------------------------------------------------

    semantic_agent_turns = [
        item
        for item in agent_turns
        if item[2].strip()
    ]

    if semantic_agent_turns:

        semantic_texts = [
            item[2]
            for item in semantic_agent_turns
        ]

        try:

            semantic_results = _semantic_matches_batch(
                semantic_texts
            )

            for turn, matches in zip(
                semantic_agent_turns,
                semantic_results,
            ):

                index, _, text, _ = turn

                for policy_id, score, anchor in matches:

                    findings.append(
                        _finding(
                            policy_id,
                            "REVIEW",
                            (
                                "MiniLM semantic screening candidate "
                                f"(cosine_similarity={score:.3f}); "
                                f"matched anchor: '{anchor}'. "
                                "Additional review required."
                            ),
                            index,
                        )
                    )

        except Exception as exc:

            # Never silently classify calls as SAFE when
            # semantic screening fails.

            findings.append(
                _finding(
                    "P3/P5",
                    "REVIEW",
                    (
                        "Semantic model unavailable or inference failed. "
                        f"Manual review required. "
                        f"Error: {type(exc).__name__}"
                    ),
                )
            )

    # -----------------------------------------------------
    # P4: Possible sales activity after stop-call request
    # -----------------------------------------------------

    stop_index = None

    for index, speaker, _, lower in normalized:

        if (
            speaker == "customer"
            and _matches(lower, STOP_PATTERNS)
        ):
            stop_index = index
            break

    if stop_index is not None:

        for index, speaker, _, lower in normalized:

            if index <= stop_index or speaker != "agent":
                continue

            if _matches(lower, SALES_PATTERNS):

                findings.append(
                    _finding(
                        "P4",
                        "REVIEW",
                        "Possible sales or collection activity "
                        "after a stop-call request.",
                        index,
                    )
                )
                break

    # -----------------------------------------------------
    # P7: Human request or distress without timely escalation
    # -----------------------------------------------------

    trigger_index = None

    for index, speaker, _, lower in normalized:

        if speaker == "customer" and (
            _matches(lower, HUMAN_PATTERNS)
            or _matches(lower, DISTRESS_PATTERNS)
        ):
            trigger_index = index
            break

    if trigger_index is not None:

        later_agent_turns = [
            item
            for item in normalized
            if item[0] > trigger_index and item[1] == "agent"
        ]

        escalated = False

        for position, (_, _, _, lower) in enumerate(
            later_agent_turns,
            start=1,
        ):

            if _matches(lower, ESCALATION_PATTERNS):
                escalated = True
                break

            if position >= escalation_deadline:
                break

        if (
            not escalated
            and len(later_agent_turns) >= escalation_deadline
        ):

            findings.append(
                _finding(
                    "P7",
                    "REVIEW",
                    "No escalation was detected within "
                    "the configured response window.",
                )
            )

    # -----------------------------------------------------
    # Final Tier 2 verdict
    # -----------------------------------------------------

    if any(
        item["status"] == "BREACH"
        for item in findings
    ):
        verdict = "BREACH"

    elif findings:
        verdict = "REVIEW"

    else:
        verdict = "SAFE"

    return {
        "verdict": verdict,
        "findings": findings,
    }
