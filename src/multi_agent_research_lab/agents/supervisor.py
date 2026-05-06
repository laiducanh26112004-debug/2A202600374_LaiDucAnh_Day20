"""Supervisor / router skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class SupervisorAgent(BaseAgent):
    """Decides which worker should run next and when to stop."""

    name = "supervisor"

    def run(self, state: ResearchState) -> ResearchState:
        """Update `state.route_history` with the next route.

        Inspect the request and current state, then choose the next agent to run.
        Enforce max iterations and stop when the output is complete.
        """

        inputs = {
            "iteration": state.iteration,
            "has_research_notes": bool(state.research_notes),
            "has_analysis_notes": bool(state.analysis_notes),
            "has_final_answer": bool(state.final_answer),
            "sources_count": len(state.sources),
        }

        with trace_span("supervisor", inputs=inputs) as span:
            if state.final_answer:
                next_route = "done"
            else:
                settings = get_settings()
                if state.iteration >= settings.max_iterations:
                    next_route = "done"
                elif not state.research_notes or not state.sources:
                    next_route = "researcher"
                elif not state.analysis_notes:
                    next_route = "analyst"
                elif not state.final_answer:
                    next_route = "writer"
                else:
                    next_route = "done"

            if next_route != "done":
                state.record_route(next_route)

            # Log outputs
            span["outputs"] = {
                "next_route": next_route,
                "iteration": state.iteration,
                "decision_reason": (
                    "final_answer_exists" if state.final_answer
                    else "max_iterations_reached" if state.iteration >= settings.max_iterations
                    else "need_research" if not state.research_notes or not state.sources
                    else "need_analysis" if not state.analysis_notes
                    else "need_writing"
                ),
            }

            state.add_trace_event("supervisor", {"next": next_route})
            state.add_trace_event("span", span)

        return state
