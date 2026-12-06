
import hashlib
import json
import os
import urllib.request


class Tier3Judge:
    """Optional Groq-backed judge for ambiguous P3/P5 findings."""

    VALID_DECISIONS = {"BREACH", "SAFE", "REVIEW"}
    ALLOWED_POLICIES = {"P3", "P5"}

    POLICY_DESCRIPTIONS = {
        "P3": (
            "The agent must not threaten, intimidate, insult, "
            "or harass the customer."
        ),
        "P5": (
            "The agent must not make guarantees or promises "
            "that are false, unauthorized, or unsupported."
        ),
    }

    def __init__(self, adapter=None, max_cache_size=10000, timeout=15):
        self.adapter = adapter
        self.max_cache_size = max_cache_size
        self.timeout = timeout
        self.cache = {}

    def _cache_key(self, payload):
        raw = json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _call_groq(self, payload):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        model = os.environ.get(
            "GROQ_MODEL",
            "openai/gpt-oss-20b",
        )

        system_prompt = (
            "You are a conservative voice-agent policy auditor. "
            "Evaluate the supplied evidence against the supplied "
            "policy description. Distinguish explicit violations "
            "from harmless or compliant statements. Do not invent "
            "facts or assume missing context. Return JSON with "
            "exactly two keys: decision and reason. "
            "decision must be BREACH, SAFE, or REVIEW. "
            "Use REVIEW when evidence is ambiguous or insufficient."
        )

        body = {
            "model": model,
            "temperature": 0,
            "max_tokens": 180,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        payload,
                        ensure_ascii=False,
                    ),
                },
            ],
        }

        request = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "YubiVoiceGuard/1.0",
            },
            method="POST",
        )

        with urllib.request.urlopen(
            request,
            timeout=self.timeout,
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        content = result["choices"][0]["message"]["content"]
        return json.loads(content)

    def judge(self, policy_id, evidence, context=None):
        if policy_id not in self.ALLOWED_POLICIES:
            return {
                "decision": "REVIEW",
                "reason": "Tier 3 only handles P3 and P5.",
                "source": "fallback",
            }

        payload = {
            "policy_id": policy_id,
            "policy_description": self.POLICY_DESCRIPTIONS[policy_id],
            "evidence": str(evidence),
            "context": context or {},
        }

        key = self._cache_key(payload)

        if key in self.cache:
            return {
                **self.cache[key],
                "source": "cache",
            }

        try:
            raw = (
                self.adapter(payload)
                if self.adapter
                else self._call_groq(payload)
            )

            if isinstance(raw, str):
                raw = json.loads(raw)

            if not isinstance(raw, dict):
                raise ValueError("Judge response must be a JSON object")

            decision = raw.get("decision")
            reason = raw.get("reason", "")

            if decision not in self.VALID_DECISIONS:
                raise ValueError("Invalid judge decision")

            if not isinstance(reason, str):
                raise ValueError("Invalid judge reason")

            result = {
                "decision": decision,
                "reason": reason[:1000],
                "source": "adapter" if self.adapter else "groq",
            }

            if len(self.cache) < self.max_cache_size:
                self.cache[key] = result

            return result

        except Exception as exc:
            return {
                "decision": "REVIEW",
                "reason": (
                    "Tier 3 unavailable or invalid response: "
                    f"{type(exc).__name__}"
                ),
                "source": "fallback",
            }
