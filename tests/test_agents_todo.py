from multi_agent_research_lab.agents import SupervisorAgent
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow


def test_supervisor_routes_researcher_first() -> None:
    state = ResearchState(request=ResearchQuery(query="Explain multi-agent systems"))
    result = SupervisorAgent().run(state)

    assert result.route_history == ["researcher"]
    assert result.iteration == 1
    assert result.trace[0]["payload"]["next"] == "researcher"


def test_multi_agent_workflow_completes() -> None:
    state = ResearchState(request=ResearchQuery(query="Explain multi-agent systems"))
    result = MultiAgentWorkflow().run(state)

    assert result.final_answer is not None
    assert result.route_history == ["researcher", "analyst", "writer"]
    assert any(event.get("name") == "span" for event in result.trace)
