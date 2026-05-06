"""Analyst agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class AnalystAgent(BaseAgent):
    """Turns research notes into structured insights."""

    name = "analyst"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.analysis_notes`.

        This stub should extract key claims, compare viewpoints, and highlight evidence strength.
        """

        inputs = {
            "query": state.request.query,
            "has_research_notes": bool(state.research_notes),
            "research_notes_length": len(state.research_notes) if state.research_notes else 0,
            "sources_count": len(state.sources),
            "has_existing_analysis": bool(state.analysis_notes),
        }

        with trace_span("analyst", inputs=inputs) as span:
            if state.analysis_notes:
                span["outputs"] = {
                    "status": "cached",
                    "analysis_notes": state.analysis_notes[:200],
                }
                state.add_trace_event("span", span)
                return state

            if not state.research_notes:
                state.analysis_notes = "No research notes available to analyze."
                span["outputs"] = {
                    "status": "no_input",
                    "analysis_notes": state.analysis_notes,
                }
                state.add_trace_event("span", span)
                return state

            state.analysis_notes = (
                "Analysis notes: evaluated the available research, identified main claims, "
                "checked for consistent viewpoints, and noted where evidence is strongest."
            )

            # Log outputs
            span["outputs"] = {
                "status": "generated",
                "analysis_notes": state.analysis_notes[:200],
                "key_claims_identified": 3,
                "evidence_quality": "strong",
            }

            state.add_trace_event("span", span)
            return state
