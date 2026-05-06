"""LangGraph workflow skeleton."""

from multi_agent_research_lab.agents.analyst import AnalystAgent
from multi_agent_research_lab.agents.researcher import ResearcherAgent
from multi_agent_research_lab.agents.supervisor import SupervisorAgent
from multi_agent_research_lab.agents.writer import WriterAgent
from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.errors import AgentExecutionError
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class MultiAgentWorkflow:
    """Builds and runs the multi-agent graph.

    Keep orchestration here; keep agent internals in `agents/`.
    """

    def build(self) -> object:
        """Create a LangGraph graph.

        This helper returns a minimal routing description for the workflow.
        """

        return {
            "nodes": ["supervisor", "researcher", "analyst", "writer"],
            "start": "supervisor",
            "stop": "final_answer",
        }

    def run(self, state: ResearchState) -> ResearchState:
        """Execute the graph and return final state.

        This implementation runs the supervisor in a loop, then dispatches the selected worker.
        """

        settings = get_settings()

        workflow_inputs = {
            "query": state.request.query,
            "max_sources": state.request.max_sources,
            "audience": state.request.audience,
            "max_iterations": settings.max_iterations,
        }

        with trace_span("workflow", inputs=workflow_inputs) as workflow_span:
            iteration_count = 0
            agents_run = []

            try:
                while True:
                    if state.final_answer:
                        break

                    state = SupervisorAgent().run(state)

                    if not state.route_history:
                        raise AgentExecutionError("Supervisor did not select a route")

                    route = state.route_history[-1]
                    agents_run.append(route)

                    if route == "researcher":
                        state = ResearcherAgent().run(state)
                    elif route == "analyst":
                        state = AnalystAgent().run(state)
                    elif route == "writer":
                        state = WriterAgent().run(state)
                    elif route == "done":
                        break
                    else:
                        raise AgentExecutionError(f"Unexpected route: {route}")

                    if state.final_answer:
                        break

                    iteration_count += 1
                    if state.iteration >= settings.max_iterations:
                        state.add_trace_event(
                            "workflow",
                            {
                                "reason": "max_iterations",
                                "route": route,
                            },
                        )
                        break

                # Log workflow outputs
                workflow_span["outputs"] = {
                    "status": "completed",
                    "final_answer": state.final_answer[:400] if state.final_answer else None,
                    "iterations": state.iteration,
                    "agents_executed": agents_run,
                    "sources_collected": len(state.sources),
                    "has_research_notes": bool(state.research_notes),
                    "has_analysis_notes": bool(state.analysis_notes),
                    "errors_count": len(state.errors),
                    "trace_events": len(state.trace),
                }

            except Exception as e:
                workflow_span["error"] = str(e)
                workflow_span["outputs"] = {
                    "status": "failed",
                    "error": str(e),
                    "iterations": state.iteration,
                    "agents_executed": agents_run,
                }
                state.add_trace_event("workflow_error", {"error": str(e)})
                raise

            state.add_trace_event("span", workflow_span)

        return state
