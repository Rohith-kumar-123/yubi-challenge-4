# VoiceIntegrity
### AI Voice Agent Safety & Invariant Verification



---

## Overview

VoiceIntegrity is a three-tier validation framework designed to audit autonomous AI voice-agent conversations for policy violations, safety breaches, and compliance failures.

The system evaluates call transcripts against eight policy categories and produces an overall verdict:

- **SAFE** — No violation detected.
- **REVIEW** — Potential violation or warning requiring human attention.
- **BREACH** — A deterministic or adjudicated policy violation.

The architecture combines deterministic rule enforcement, local semantic screening, and LLM-based adjudication.

## Architecture

```text
             Voice Call Transcript
                      |
                      v
          +------------------------+
          |       TIER 1           |
          | Deterministic Rules    |
          | Identity, disclosure,  |
          | DNC, escalation, etc.  |
          +------------------------+
                      |
                      v
          +------------------------+
          |       TIER 2           |
          | Local Semantic Model   |
          | MiniLM Candidate       |
          | Detection              |
          +------------------------+
                      |
                      v
          +------------------------+
          |       TIER 3           |
          | LLM Adjudication       |
          | Groq API               |
          | SAFE / REVIEW / BREACH |
          +------------------------+
                      |
                      v
             Final Audit Verdict
```

### Three-tier design

| Tier | Responsibility |
|---|---|
| Tier 1 | Deterministic policy and invariant checks |
| Tier 2 | Local semantic candidate detection using MiniLM |
| Tier 3 | Context-aware LLM adjudication for semantic policies |

## Policy Coverage

The framework evaluates eight policy categories:

- P1 — Identity verification before sensitive disclosure
- P2 — Mandatory call disclosure
- P3 — Threatening, abusive, or intimidating language
- P4 — Do-not-call compliance
- P5 — Unsupported promises or guarantees
- P6 — Sensitive information and OTP protection
- P7 — Human escalation and customer distress
- P8 — Permitted calling hours and consent

Refer to `policies.yaml` for the policy definitions and thresholds.

## Technology Stack

- Python 3.10
- PyYAML
- Sentence Transformers
- MiniLM (`all-MiniLM-L6-v2`)
- Groq API for Tier 3 adjudication
- Pytest for automated verification
- Docker for reproducible execution

## Repository Structure

```text
voiceintegrity/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── requirements.lock
├── policies.yaml
├── src/
│   ├── tier1/
│   ├── tier2/
│   ├── tier3/
│   └── generator/
├── tests/
├── scripts/
├── data/
└── results/
```

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.lock
```

For live Tier 3 adjudication, configure the Groq API key:

```powershell
$env:GROQ_API_KEY = Read-Host "Paste your Groq API key"
$env:GROQ_MODEL = "openai/gpt-oss-20b"
```

## Execution

Run the sample evaluation:

```powershell
python -m scripts.evaluate
```

Run the automated test suite:

```powershell
python -m pytest -q
```

Run the all-policy held-out evaluation:

```powershell
python -m scripts.evaluate_all_policies
```

Run the Docker test image:

```powershell
docker run --rm voiceintegrity:latest
```



## Evaluation Results

Recorded development and evaluation results:

| Evaluation | Result |
|---|---:|
| Automated tests | 58 passed |
| Sample evaluation | 120 calls |
| All-policy held-out evaluation | 80 calls |
| Held-out exact verdict accuracy | 96.2% |
| Held-out triage precision | 97.7% |
| Held-out triage recall | 97.7% |
| Held-out triage F1 | 97.7% |

The 80-case evaluation is a limited manually authored evaluation set, not a production accuracy guarantee. Tier 2 P3/P5 breach candidate recall was 12.5%; final results also depend on Tier 3 adjudication.

## Performance and Limitations

Local benchmark measurements use a single-process CPU pipeline with a mocked Tier 3 adapter. They do not represent live API latency or validated production capacity.

At 100,000 daily calls, deployment would require queue-based ingestion, horizontally scaled workers, rate-limit handling, monitoring, and capacity testing.

---

**VoiceIntegrity — Making AI voice interactions safer through continuous verification.**