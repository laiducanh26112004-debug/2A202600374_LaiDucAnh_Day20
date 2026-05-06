"""Tracing hooks with LangSmith integration."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from typing import Any

from multi_agent_research_lab.core.config import get_settings


def init_langsmith() -> None:
    """Initialize LangSmith environment variables from settings."""
    settings = get_settings()
    if settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
        os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"


# Initialize on module load
init_langsmith()


@contextmanager
def trace_span(
    name: str,
    inputs: dict[str, Any] | None = None,
    run_type: str = "agent",
) -> Iterator[dict[str, Any]]:
    """Span context with LangSmith integration.

    Captures inputs and outputs for full observability.
    If LANGSMITH_API_KEY is set, traces are sent to LangSmith.
    Otherwise, this is a simple local span for debugging.
    """
    
    started = perf_counter()
    span: dict[str, Any] = {
        "name": name,
        "inputs": inputs or {},
        "outputs": None,
        "duration_seconds": None,
        "error": None,
    }
    
    settings = get_settings()
    
    # Use LangSmith if available
    if settings.langsmith_api_key:
        try:
            from langsmith.context import trace_as_chain_group
            
            with trace_as_chain_group(name, inputs=inputs or {}) as run:
                try:
                    yield span
                    # Caller should set span["outputs"] before exiting context
                    if span.get("outputs") is not None:
                        run.end(outputs=span["outputs"])
                except Exception as e:
                    span["error"] = str(e)
                    run.end(error=str(e))
                    raise
                finally:
                    span["duration_seconds"] = perf_counter() - started
        except ImportError:
            # Fallback to simple tracing if langsmith not installed
            try:
                yield span
            finally:
                span["duration_seconds"] = perf_counter() - started
    else:
        # Simple local tracing
        try:
            yield span
        finally:
            span["duration_seconds"] = perf_counter() - started
