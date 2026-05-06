"""Optional critic agent skeleton for bonus work."""

import re

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.core.schemas import AgentName, AgentResult
from multi_agent_research_lab.core.state import ResearchState


class CriticAgent(BaseAgent):
    """Optional fact-checking and safety-review agent."""

    name = "critic"

    def run(self, state: ResearchState) -> ResearchState:
        """Validate final answer and append findings.

        TODO(student): Add fact-check, citation coverage, or hallucination checks.
        """

        final_answer = (state.final_answer or "").strip()
        if not final_answer:
            review = (
                "No final answer was produced. The critic cannot validate content when the writer has not created a response."
            )
            state.agent_results.append(
                AgentResult(
                    agent=AgentName.CRITIC,
                    content=review,
                    metadata={"issue_found": True, "reason": "missing_final_answer"},
                )
            )
            return state

        findings: list[str] = []
        issues: list[str] = []

        if not state.sources:
            issues.append("No source documents were available to validate citations or evidence.")
        elif len(state.sources) < 2:
            findings.append("Only a small evidence base was available, so validation is limited.")

        citation_pattern = re.compile(r"\[(?:\d+|[A-Za-z0-9_-]+)\]|https?://|source", re.IGNORECASE)
        citations_found = bool(citation_pattern.search(final_answer))
        if citations_found:
            findings.append("The final answer includes citation-like references or source indicators.")
        else:
            issues.append(
                "The final answer does not appear to include citations or explicit source references. "
                "This may reduce traceability for factual claims."
            )

        if len(final_answer.split()) < 80:
            findings.append("The response is concise, but it may be too brief to fully cover the topic.")

        if state.analysis_notes and "weak evidence" in state.analysis_notes.lower():
            issues.append(
                "The analyst flagged weak evidence, so the final answer should be reviewed closely for unsupported claims."
            )

        if not issues:
            summary = "No major factual or citation issues found."
        else:
            summary = "The critic identified the following concerns:\n" + "\n".join(f"- {issue}" for issue in issues)

        review = (
            "Critic review summary:\n"
            + "\n".join(f"- {item}" for item in findings)
            + ("\n" if findings and issues else "")
            + summary
        )

        state.agent_results.append(
            AgentResult(
                agent=AgentName.CRITIC,
                content=review,
                metadata={
                    "source_count": len(state.sources),
                    "citations_detected": citations_found,
                    "issues_found": bool(issues),
                },
            )
        )
        return state
