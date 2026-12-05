
from pathlib import Path

from src.generator.generate import load_policies, build_records

ROOT = Path(__file__).resolve().parents[1]


def test_heldout_policies_excluded():
    policies = load_policies(ROOT / "policies.yaml")

    records = build_records(
        policies,
        count_per_class=1,
        seed=42
    )

    policy_ids = {
        record["policy_id"]
        for record in records
        if record["policy_id"]
    }

    assert "P3" not in policy_ids
    assert "P5" not in policy_ids


def test_same_seed_produces_same_records():
    policies = load_policies(ROOT / "policies.yaml")

    first = build_records(policies, 2, seed=42)
    second = build_records(policies, 2, seed=42)

    assert first == second


def test_heldout_can_be_included_explicitly():
    policies = load_policies(ROOT / "policies.yaml")

    records = build_records(
        policies,
        count_per_class=1,
        seed=42,
        include_heldout=True
    )

    policy_ids = {
        record["policy_id"]
        for record in records
        if record["policy_id"]
    }

    assert "P3" in policy_ids
    assert "P5" in policy_ids
