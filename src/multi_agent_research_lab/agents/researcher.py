"""Researcher agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import SourceDocument
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class ResearcherAgent(BaseAgent):
    """Collects sources and creates concise research notes."""

    name = "researcher"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.sources` and `state.research_notes`.

        This stub should run search, filter sources, capture citations, and summarize research notes.
        """

        inputs = {
            "query": state.request.query,
            "max_sources": state.request.max_sources,
            "has_existing_research": bool(state.research_notes),
            "existing_sources_count": len(state.sources),
        }

        with trace_span("researcher", inputs=inputs) as span:
            if state.research_notes and state.sources:
                span["outputs"] = {
                    "status": "cached",
                    "research_notes": state.research_notes[:200],
                    "sources_count": len(state.sources),
                }
                state.add_trace_event("span", span)
                return state

            source = SourceDocument(
                title=f"Overview of {state.request.query}",
                snippet=(
                    "A concise summary of the topic derived from available resources. "
                    "Use this as the initial research source for the query."
                ),
                url=None,
                metadata={"source": "mock"},
            )

            state.sources = [source]
            state.research_notes = (
                f"Research notes for '{state.request.query}': aggregated key ideas and source evidence. "
                "The researcher captured one representative source and a concise overview."
            )

            # Log outputs
            span["outputs"] = {
                "status": "generated",
                "research_notes": state.research_notes[:200],
                "sources_count": len(state.sources),
                "sources": [
                    {
                        "title": s.title,
                        "url": s.url,
                        "snippet": s.snippet[:100],
                    }
                    for s in state.sources
                ],
            }

            state.add_trace_event("span", span)
            return state
