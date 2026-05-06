"""LLM client abstraction.

Production note: agents should depend on this interface instead of importing an SDK directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from multi_agent_research_lab.core.errors import AgentExecutionError
from dotenv import load_dotenv

# Ensure .env is loaded from project root (handles running from subdirectories)
# From services/llm_client.py: parent.parent.parent.parent = project root
project_root = Path(__file__).parent.parent.parent.parent
env_path = project_root / ".env"
load_dotenv(dotenv_path=env_path)

@dataclass(frozen=True)
class LLMResponse:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None


class LLMClient:
    """Provider-agnostic LLM client.

    This lab starter uses an OpenAI-compatible API URL. For this particular lab setup we route
    requests to Groq (OpenAI-compatible) while keeping the same env var names.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv(
            "OPENAI_BASE_URL", "https://api.groq.com/openai/v1"
        )
        self.model = model or os.getenv("OPENAI_MODEL", "qwen/qwen3-32b")

    @retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Return a model completion with tracing."""

        from multi_agent_research_lab.observability.tracing import trace_span

        inputs = {
            "model": self.model,
            "system_prompt": system_prompt[:150],
            "user_prompt": user_prompt[:300],
        }

        with trace_span("llm_completion", inputs=inputs) as span:
            # Lazy import to avoid requiring openai extra during some test runs
            try:
                from openai import OpenAI
            except Exception as exc:  # pragma: no cover
                raise AgentExecutionError(
                    "openai package is required for LLMClient when calling a real provider"
                ) from exc

            if not self.api_key:
                # Safe fallback for local tests without keys.
                # Keeps skeleton behavior deterministic-ish.
                response = LLMResponse(
                    content=(
                        "[LLM unavailable: missing OPENAI_API_KEY]. "
                        "This is a fallback response; implement provider integration for real runs."
                    )
                )
                span["outputs"] = {
                    "status": "fallback",
                    "content": response.content[:200],
                    "reason": "missing_api_key",
                }
                return response

            client: Any = OpenAI(api_key=self.api_key, base_url=self.base_url)

            try:
                resp = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.2,
                )
            except Exception as exc:
                span["error"] = str(exc)
                raise AgentExecutionError(f"LLM completion failed: {exc}") from exc

            content = resp.choices[0].message.content or ""
            usage = getattr(resp, "usage", None)

            input_tokens = getattr(usage, "prompt_tokens", None) if usage is not None else None
            output_tokens = getattr(usage, "completion_tokens", None) if usage is not None else None

            # Cost calculation intentionally left as None unless model pricing is added.
            response = LLMResponse(
                content=content,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cost_usd=None,
            )

            # Log outputs with token usage
            span["outputs"] = {
                "status": "success",
                "content": content[:300],
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": (input_tokens or 0) + (output_tokens or 0) if input_tokens and output_tokens else None,
                "cost_usd": None,
            }

            return response
