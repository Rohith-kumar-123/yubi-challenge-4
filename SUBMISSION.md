# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Project Name:** VoiceIntegrity  
**Candidate Name:** R. Rohith Kumar  
**Institution & Roll Identifier:** Vellore Institute of Technology, Vellore | 23BDS0144  
**GitHub Repository:** https://github.com/Rohith-kumar-123/yubi-challenge-4  

**Target Commit Hash:** `[1546c95873203afdf2f0bea0873d25d7be6a127e]`

---

## 1. Problem Definition

Autonomous AI voice agents can unintentionally violate safety policies while interacting with customers. These violations may include disclosing sensitive information without verification, ignoring do-not-call requests, making unsupported promises, using abusive language, or failing to escalate distress situations.

VoiceIntegrity provides an automated framework to audit voice-agent conversations against defined safety policies. It evaluates transcripts, identifies policy violations, and assigns one of three verdicts: **SAFE, REVIEW, or BREACH**. It combines deterministic checks, semantic analysis, and language-model-based judgment to improve audit coverage and consistency.

## 2. Solution Approach

VoiceIntegrity uses a three-tier auditing architecture:

- **Tier 1 — Deterministic Auditor:** Applies explicit rules to detect critical policy violations, including disclosure failures, do-not-call violations, sensitive-data exposure, escalation requirements, and calling-hour restrictions.
- **Tier 2 — Semantic Classifier:** Uses Sentence Transformers with `all-MiniLM-L6-v2` to identify semantically similar policy violations, including paraphrased or less obvious language.
- **Tier 3 — LLM Judge:** Uses a language-model-based judge to assess cases requiring additional contextual reasoning. Unreliable or unavailable responses are handled conservatively.

The tiers work together to produce an auditable verdict and associated findings.

## 3. User Interface Design

The primary interface is a command-line evaluation workflow. Users can execute the auditor, run automated tests, evaluate sample conversations, and inspect machine-readable JSON reports containing verdicts and policy-level findings. The design prioritizes reproducibility and integration into automated monitoring pipelines. **Future updates could introduce a web-based dashboard** for visualizing safety trends, policy-wise violation rates, historical evaluations, and audit results, making the system more accessible to monitoring teams.

## 4. System Architecture & Technical Approach

The system is implemented in Python and organized into separate modules:

- `src/tier1/` — Deterministic policy auditors and invariant checks.
- `src/tier2/` — Semantic classification.
- `src/tier3/` — Contextual LLM judge.
- `src/generator/` — Evaluation conversation generation.
- `tests/` — Automated component and policy tests.
- `scripts/` — Evaluation and benchmarking workflows.
- `policies.yaml` — Configurable policy information.

The system covers eight policy categories:

- P1: Identity verification before sensitive disclosure.
- P2: Mandatory call disclosure.
- P3: Threatening, abusive, or intimidating language.
- P4: Do-not-call compliance.
- P5: Unsupported promises or guarantees.
- P6: Sensitive information and OTP protection.
- P7: Human escalation and customer distress.
- P8: Calling hours and consent.

Python supports modular testing and ML integration. MiniLM provides compact semantic embeddings, while Tier 3 handles cases requiring contextual interpretation.

## 5. Invariants, Concurrency & Edge Conditions

The implementation emphasizes these safety invariants:

1. Sensitive information must not be disclosed before required identity verification.
2. Mandatory disclosures must be checked.
3. Do-not-call requests must be respected.
4. Sensitive information, including OTPs, must be protected.
5. Required human escalation must not be overlooked.
6. Calling-hour and consent restrictions must be enforced.
7. Uncertain outcomes should be handled conservatively through REVIEW.

The test suite covers individual policy modules, auditor behavior, generator functionality, and Tier 3 integration. Separating deterministic checks from semantic analysis helps isolate failures.

## 6. Empirical Benchmarks & Performance Metrics

Evaluation was performed using Python 3.10.11 in a CPU-only environment.

**Automated testing:** 58 tests passed.

**Sample evaluation:** 120 generated calls were evaluated in approximately 7.57 seconds, with 100% exact verdict accuracy on that sample dataset. This is a development result, not a production accuracy guarantee.

**Held-out evaluation:** An 80-case manually authored dataset produced:

- Exact verdict accuracy: **96.2%**
- Triage precision: **97.7%**
- Triage recall: **97.7%**
- Triage F1-score: **97.7%**
- Tier 2 P3/P5 BREACH candidate recall: **12.5%**

Per-policy exact accuracy: P1: 100%, P2: 100%, P3: 90%, P4: 100%, P5: 80%, P6: 100%, P7: 100%, P8: 100%.

A local benchmark using a mocked Tier 3 judge recorded mean latency of approximately 21.47 ms and P95 latency of 28.03 ms. These measurements exclude live LLM network latency and are not production throughput guarantees.

## 7. Trade-Off Analysis & Scalability Limits

Deterministic checks provide predictable enforcement for clearly defined policies. Semantic classification helps identify paraphrased violations, while the LLM judge adds contextual reasoning. However, the latter introduces external-service latency, cost, and availability dependencies.

At higher workloads, likely bottlenecks include semantic-model inference, external LLM request limits, and concurrent processing. Potential improvements include batching, asynchronous workers, queue-based ingestion, model optimization, caching, and partitioning workloads across worker processes. Production-scale operation at 100,000 or more calls per day requires further peak-load, availability, and live-service testing.

## 8. AI Assistance Audit Log

**Tools used:** ChatGPT for architectural discussions, code-generation assistance, debugging, test development, evaluation analysis, and documentation. A Groq-hosted language model (`openai/gpt-oss-20b`) was integrated into the Tier 3 judge.

**Flaw 1 — Adapter mismatch:** AI-assisted integration used separate arguments while the Tier 3 judge expected a single payload object. This caused a runtime argument mismatch. I traced the adapter-to-judge call path, corrected the interface, and verified it through automated tests.

**Flaw 2 — Semantic detection weakness:** Held-out testing revealed only 12.5% Tier 2 BREACH candidate recall for P3/P5. I retained complementary deterministic and contextual checks and documented this limitation rather than treating semantic classification as sufficient by itself.

**Flaw 3 — Evaluation overconfidence:** Initial sample results could give an overly optimistic impression of system performance. I added a separate held-out evaluation workflow covering all eight policies and reported its results independently, exposing weaknesses particularly in P3 and P5.

**My intervention:** I reviewed generated code, investigated runtime failures, executed automated tests, compared sample and held-out results, and documented limitations instead of treating AI-generated implementations or scores as automatically correct.

**Conclusion:** VoiceIntegrity demonstrates a modular approach to auditing AI voice-agent conversations through deterministic rules, semantic classification, and contextual judgment. Its measured results and documented limitations provide a foundation for further robustness and scalability improvements.
