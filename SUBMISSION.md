# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** R. Rohith Kumar
**Institution & Roll Identifier:** [VELLORE INSTITUTE OF TECHNOLOGY,VELLORE] | 23BDS0144
**GitHub Repository Link:** https://github.com/Rohith-kumar-123/yubi-challenge-4
**Target Commit Hash:** [1d3f20f52dc9533b1f5b342ab52b9200b342e302]

## 1. Problem Definition

Autonomous voice agents can violate customer-protection policies through incorrect identity handling, missing disclosures, threatening language, unsupported promises, mishandling sensitive information, failure to respect do-not-call requests, delayed escalation, and calls outside permitted hours.

The objective is to build a validation framework that continuously audits voice-agent conversations, detects policy violations, and provides explainable safety decisions at a target operating scale of 100,000 daily calls.

## 2. Solution Approach with Use Case

VoiceIntegrity processes a call transcript and evaluates it through three stages:

1. A call transcript enters the auditor with speaker turns and available call metadata.
2. Tier 1 checks deterministic policy invariants.
3. Tier 2 performs local semantic screening and identifies potentially unsafe utterances.
4. Tier 3 uses an LLM judge to adjudicate relevant semantic evidence.
5. The system produces SAFE, REVIEW, or BREACH with supporting findings.

The design prioritizes deterministic enforcement for strict invariants and uses ML/LLM components where contextual language interpretation is needed. This balances reliability, interpretability, and semantic coverage.

## 3. User Interface Design

An optional Streamlit dashboard allows users to enter agent/customer transcripts, configure call metadata, run an audit, inspect tier-level findings, and download JSON results. The primary interface is also available through command-line evaluation scripts.

## 4. System Architecture & Technical Approach

The system is modularized into three tiers:

- **Tier 1 — Deterministic auditor:** Python policy checks for P1, P2, P4, P6, P7, and P8, including identity verification, disclosure, do-not-call, sensitive data, escalation, and calling-window constraints.
- **Tier 2 — Semantic screening:** Sentence Transformers with `all-MiniLM-L6-v2` generate embeddings. Cosine similarity against policy-derived semantic anchors identifies P3 and P5 candidates. Thresholds are screening thresholds, not calibrated probabilities.
- **Tier 3 — LLM adjudication:** A Groq-hosted language model evaluates semantic evidence and returns BREACH, SAFE, or REVIEW. Unavailable or invalid responses fall back to REVIEW.

The auditor uses structured call records, ordered conversation turns, policy configuration, and structured findings. This supports modular testing and explainable decisions.

## 5. Invariants, Concurrency & Edge Conditions

The framework tests identity-before-disclosure ordering, disclosure deadlines, stop-call enforcement, OTP protection, timely escalation, consent and calling-hour boundaries, semantic threats, and unsupported guarantees.

The test suite contains 58 passing tests. Evaluation includes safe, violating, and review-required examples across eight policy categories. A concurrent benchmark measures shared-auditor execution at 1, 2, and 4 workers. It is a local benchmark, not a distributed production-load test.

## 6. Empirical Benchmarks & Performance Metrics

An 80-case all-policy evaluation produced:

- Exact verdict accuracy: **96.2%**
- Triage precision: **97.7%**
- Triage recall: **97.7%**
- Triage F1: **97.7%**
- Tier 2 P3/P5 breach candidate recall: **12.5% (1/8)**

The evaluation took 71.59 seconds. These results represent a limited manually authored evaluation set, not a statistically representative production benchmark.

The local single-process CPU benchmark, using a mocked Tier 3 adapter, measured 21.47 ms mean latency, 20.02 ms median latency, and 28.03 ms P95 latency over 100 iterations. Environment: Python 3.10.11, CPU-only PyTorch 2.9.0, and MiniLM embeddings. Live Groq latency is excluded.

## 7. Trade-Off Analysis & Scalability Limits

Deterministic rules provide predictable enforcement but cannot interpret every contextual statement. MiniLM provides inexpensive local screening but has limited semantic recall. Tier 3 improves contextual adjudication but introduces network latency, API quotas, cost, and availability dependencies.

The local concurrency benchmark does not establish capacity for 100,000 daily calls or 10× peak throughput. At higher scale, the main bottlenecks are CPU inference, shared model execution, and external LLM rate limits. A production design would use asynchronous ingestion, partitioned queues, horizontally scaled stateless audit workers, model batching, bounded retries, caching, and a separate human-review queue.

## 8. AI Assistance Audit Log

AI assistance used: ChatGPT for architecture discussion, implementation support, debugging, test design, and documentation; Groq-hosted LLM adjudication is also part of the application.

One AI-generated integration flaw used a three-argument adapter interface while the Tier 3 judge expected a single payload dictionary. This caused a `TypeError`. The mismatch was diagnosed by inspecting the judge interface and corrected by changing the adapter to accept the expected payload. Tests were rerun after the correction.

---

**End of Submission**
