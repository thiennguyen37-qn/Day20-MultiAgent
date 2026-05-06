"""Writer agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import AgentName, AgentResult
from multi_agent_research_lab.core.state import ResearchState


class WriterAgent(BaseAgent):
    """Produces final answer from research and analysis notes."""

    name = "writer"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.final_answer`.

        TODO(student): Synthesize a clear response with citations or source references.
        """

        if not state.research_notes:
            state.final_answer = (
                "Unable to produce a final answer because research notes are missing. "
                "Please ensure the researcher agent has collected source material and summaries."
            )
        else:
            summary = [
                "Final response:",
                "Based on the collected research, here are the main points:",
            ]
            summary.append(state.research_notes.strip())

            if state.analysis_notes:
                summary.extend([
                    "\nAnalysis summary:",
                    state.analysis_notes.strip(),
                ])
            else:
                summary.append(
                    "\nNo analyst insights were available, so this response is based primarily on the research notes."
                )

            citations = []
            for index, source in enumerate(state.sources, start=1):
                if source.url:
                    citations.append(f"[{index}] {source.title}: {source.url}")
                else:
                    citations.append(f"[{index}] {source.title}")

            if citations:
                summary.extend([
                    "\nSources:",
                    *citations,
                ])

            state.final_answer = "\n".join(summary)

        state.agent_results.append(
            AgentResult(
                agent=AgentName.WRITER,
                content=state.final_answer,
                metadata={
                    "research_present": bool(state.research_notes),
                    "analysis_present": bool(state.analysis_notes),
                    "source_count": len(state.sources),
                },
            )
        )

        return state
