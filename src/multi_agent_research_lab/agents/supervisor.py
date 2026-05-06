"""Supervisor / router skeleton."""

import logging

from multi_agent_research_lab.agents.base import BaseAgent

from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class SupervisorAgent(BaseAgent):
    """Decides which worker should run next and when to stop."""

    name = "supervisor"

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        """Initialize with an LLM client for routing decisions."""
        self.logger = logging.getLogger(__name__)
        self.llm_client = llm_client or LLMClient()


    def run(self, state: ResearchState) -> ResearchState:
        """Update `state.route_history` with the next route using LLM-based routing.
        """

        if state.errors:
            next_route = "done"
            state.add_trace_event("supervisor", {"reason": "errors_present", "errors": state.errors.copy()})
            state.record_route(next_route)
            return state

        if len(state.route_history) >= 10:  # Tăng lên một chút cho linh hoạt
            next_route = "done"
            state.add_trace_event("supervisor", {"reason": "max_iterations_reached"})
            state.record_route(next_route)
            return state

        # Prompt thiết kế để ép LLM trả về một trong các keyword mong muốn
        system_prompt = (
            "You are a research supervisor. Your job is to orchestrate a team of agents:\n"
            "- 'researcher': finds facts and sources.\n"
            "- 'analyst': interprets data and finds patterns.\n"
            "- 'writer': synthesizes everything into a final response.\n"
            "- 'done': only if the final answer is complete and satisfactory.\n"
            "Respond ONLY with one of these words: researcher, analyst, writer, done."
        )

        user_prompt = f"""
Original User Request: {state.request.query}

Current Progress:
- Research Notes: {state.research_notes or "Empty"}
- Analysis Notes: {state.analysis_notes or "Empty"}
- Final Answer: {state.final_answer or "Not written yet"}
- History of steps: {', '.join(state.route_history)}

Based on the progress, what is the next logical step?
"""

        try:
            response = self.llm_client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            
            # Clean up response to ensure it's just the keyword
            next_route = response.content.strip().lower().replace(".", "").replace("'", "")
            
                        # Validation: Nếu LLM trả lời linh tinh thì fallback về logic cũ
            valid_routes = ["researcher", "analyst", "writer", "done"]
            if next_route not in valid_routes:
                self.logger.warning(f"Invalid route from LLM: {next_route}. Falling back.")

                if not state.research_notes:
                    next_route = "researcher"
                elif not state.analysis_notes:
                    next_route = "analyst"
                else:
                    next_route = "writer"

        except Exception as e:
            # Fallback nếu LLM lỗi
            next_route = "researcher" if not state.research_notes else "writer"
            state.errors.append(f"Supervisor LLM error: {str(e)}")

        state.add_trace_event("supervisor", {"next_route": next_route, "reasoning": "llm_decision"})
        state.record_route(next_route)
        return state

