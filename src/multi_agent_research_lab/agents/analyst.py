"""Analyst agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import AgentName, AgentResult
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class AnalystAgent(BaseAgent):
    """Turns research notes into structured insights using LLM."""

    name = "analyst"

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        """Initialize with an LLM client for analysis."""
        self.llm_client = llm_client or LLMClient()

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.analysis_notes` using LLM.
        """

        research_notes = (state.research_notes or "").strip()
        if not research_notes:
            state.analysis_notes = "No research notes available to analyze."
            return state

        system_prompt = (
            "You are a critical Research Analyst. Your job is to:\n"
            "1. Extract the most important claims from research notes.\n"
            "2. Identify different perspectives or conflicting information.\n"
            "3. Flag areas where evidence is weak or missing.\n"
            "4. Provide a structured summary of your analysis."
        )

        user_prompt = f"""
Research Notes to analyze:
{research_notes}

Task: Provide a critical analysis including Key Claims, Evidence Strength, and Missing Information.
"""

        try:
            response = self.llm_client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            state.analysis_notes = response.content
        except Exception as e:
            # Fallback to simple logic if LLM fails
            state.analysis_notes = f"Analysis failed but here are the raw notes: {research_notes[:200]}..."
            state.errors.append(f"Analyst LLM error: {str(e)}")

        state.agent_results.append(
            AgentResult(
                agent=AgentName.ANALYST,
                content=state.analysis_notes,
                metadata={
                    "research_length": len(research_notes),
                },
            )
        )
        return state

