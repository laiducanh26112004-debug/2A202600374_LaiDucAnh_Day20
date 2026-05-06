"""Writer agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class WriterAgent(BaseAgent):
    """Produces final answer from research and analysis notes."""

    name = "writer"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.final_answer`.

        This stub should synthesize a clear response and include citations or source references as needed.
        """

        inputs = {
            "query": state.request.query,
            "has_research_notes": bool(state.research_notes),
            "has_analysis_notes": bool(state.analysis_notes),
            "research_notes_length": len(state.research_notes) if state.research_notes else 0,
            "analysis_notes_length": len(state.analysis_notes) if state.analysis_notes else 0,
            "has_existing_answer": bool(state.final_answer),
        }

        with trace_span("writer", inputs=inputs) as span:
            if state.final_answer:
                span["outputs"] = {
                    "status": "cached",
                    "final_answer": state.final_answer[:200],
                }
                state.add_trace_event("span", span)
                return state

            if not state.research_notes:
                state.final_answer = "Unable to produce an answer because research notes are missing."
                span["outputs"] = {
                    "status": "error",
                    "final_answer": state.final_answer,
                    "reason": "missing_research_notes",
                }
                state.add_trace_event("span", span)
                return state

            analysis = state.analysis_notes or "The analysis step did not add extra insights."
            state.final_answer = (
                f"Final answer for '{state.request.query}':\n\n"
                f"{state.research_notes}\n\n{analysis}\n\n"
                "This response was synthesized by the writer agent using the assembled research and analysis notes."
            )

            # Log outputs
            span["outputs"] = {
                "status": "generated",
                "final_answer": state.final_answer[:300],
                "answer_length": len(state.final_answer),
                "included_sources_count": len(state.sources),
                "includes_analysis": bool(state.analysis_notes),
            }

            state.add_trace_event("span", span)
            return state
