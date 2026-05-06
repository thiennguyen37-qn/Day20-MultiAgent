"""LangGraph workflow skeleton."""

from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class MultiAgentWorkflow:
    """Builds and runs the multi-agent graph.

    Keep orchestration here; keep agent internals in `agents/`.
    """

    def build(self) -> dict[str, object]:
        """Create the workflow graph as a set of agent nodes.

        Each node is a worker agent that can update shared state. The supervisor
        chooses the next worker until the workflow reaches `done`.
        """

        from multi_agent_research_lab.agents import (
            AnalystAgent,
            CriticAgent,
            ResearcherAgent,
            SupervisorAgent,
            WriterAgent,
        )

        return {
            "supervisor": SupervisorAgent(),
            "researcher": ResearcherAgent(),
            "analyst": AnalystAgent(),
            "writer": WriterAgent(),
            "critic": CriticAgent(),
        }

    def run(self, state: ResearchState) -> ResearchState:
        """Execute the workflow until completion and return the final state."""

        graph = self.build()

        with trace_span("workflow_execution", {"query": state.request.query}):
            while True:
                with trace_span("supervisor_routing"):
                    state = graph["supervisor"].run(state)

                if not state.route_history:
                    raise StudentTodoError("Supervisor did not record a route.")

                current_route = state.route_history[-1]
                if current_route == "done":
                    break

                agent = graph.get(current_route)
                if agent is None:
                    state.errors.append(f"Unsupported route: {current_route}")
                    break

                with trace_span(f"agent_{current_route}", {"route": current_route}):
                    state = agent.run(state)

                if state.errors:
                    break

        return state
