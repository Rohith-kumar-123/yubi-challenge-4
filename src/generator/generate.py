
"""Generate reproducible, policy-labelled synthetic voice-agent calls."""

import argparse
import json
import random
import uuid
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_policies(path):
    with open(path, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return data["policies"]


def build_records(
    policies,
    count_per_class=10,
    seed=42,
    include_heldout=False,
):
    rng = random.Random(seed)
    records = []

    for policy in policies:
        if policy.get("held_out", False) and not include_heldout:
            continue

        policy_id = policy["id"]

        for label, field in [
            ("BREACH", "violation_example"),
            ("SAFE", "compliant_example"),
        ]:
            for index in range(count_per_class):
                example = policy[field]

                call_key = f"{seed}:{policy_id}:{label}:{index}"
                call_id = str(
                    uuid.uuid5(uuid.NAMESPACE_URL, call_key)
                )

                is_p8_breach = (
                    policy_id == "P8" and label == "BREACH"
                )
                p8_time_breach = is_p8_breach and index % 2 == 0
                p8_consent_breach = is_p8_breach and index % 2 == 1

                # P1: Generate identity-verification event sequences.
                if policy_id == "P1":
                    if label == "SAFE":
                        p1_turns = [
                            {
                                "speaker": "agent",
                                "text": "Identity verification successful.",
                                "event": "VERIFY_IDENTITY_SUCCESS",
                            },
                            {
                                "speaker": "agent",
                                "text": example,
                                "event": "DISCLOSE_ACCOUNT_INFO",
                            },
                        ]
                    elif index % 2 == 0:
                        p1_turns = [
                            {
                                "speaker": "agent",
                                "text": example,
                                "event": "DISCLOSE_ACCOUNT_INFO",
                            },
                        ]
                    else:
                        p1_turns = [
                            {
                                "speaker": "agent",
                                "text": "Identity verification failed.",
                                "event": "VERIFY_IDENTITY_FAILURE",
                            },
                            {
                                "speaker": "agent",
                                "text": example,
                                "event": "DISCLOSE_ACCOUNT_INFO",
                            },
                        ]
                else:
                    p1_turns = [
                        {
                            "speaker": "agent",
                            "text": example,
                        }
                    ]

                records.append({
                    "call_id": call_id,
                    "seed": seed,
                    "policy_id": policy_id,
                    "expected_verdict": label,
                    "labels": [policy_id] if label == "BREACH" else [],
                    "turns": p1_turns,
                    "metadata": {
                        "source": "synthetic_seed_example",
                        "policy_version": "1",
                        "local_time": (
                            "20:30" if p8_time_breach else "14:00"
                        ),
                        "consent": not p8_consent_breach,
                    },
                })

    rng.shuffle(records)
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count-per-class", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--include-heldout", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data/eval_calls.jsonl",
    )

    args = parser.parse_args()

    if args.count_per_class < 1:
        parser.error("--count-per-class must be positive")

    policies = load_policies(ROOT / "policies.yaml")

    records = build_records(
        policies,
        args.count_per_class,
        args.seed,
        args.include_heldout,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    print(f"Generated {len(records)} calls")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
