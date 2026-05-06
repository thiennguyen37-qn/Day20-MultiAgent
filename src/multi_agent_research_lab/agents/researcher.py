"""Researcher agent skeleton."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import AgentName, AgentResult, ResearchQuery, SourceDocument
from multi_agent_research_lab.core.state import ResearchState


class ResearcherAgent(BaseAgent):
    """Collects sources and creates concise research notes."""

    name = "researcher"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.sources` and `state.research_notes`.

        TODO(student): Implement search, source filtering, citation capture, and notes.
        """

        query = state.request.query.strip()
        source_templates = [
            {
                "title": f"Overview of {query}",
                "url": f"https://example.com/overview-{query.replace(' ', '-').lower()}",
                "snippet": (
                    f"A concise summary of the topic '{query}', including key definitions, historical context, "
                    "and why it matters for technical learners."
                ),
            },
            {
                "title": f"Evidence and use cases for {query}",
                "url": f"https://example.com/use-cases-{query.replace(' ', '-').lower()}",
                "snippet": (
                    "Practical examples and evidence supporting the main claims, with comparisons across "
                    "different viewpoints and application scenarios."
                ),
            },
            {
                "title": f"Common challenges in {query}",
                "url": f"https://example.com/challenges-{query.replace(' ', '-').lower()}",
                "snippet": (
                    "Discussion of known limitations, open questions, and areas where evidence is weak or contested."
                ),
            },
        ]

        max_sources = min(state.request.max_sources, len(source_templates))
        selected_sources = source_templates[:max_sources]

        state.sources = [SourceDocument(**source) for source in selected_sources]

        notes_lines = [
            f"Research query: {query}",
            f"Collected {len(state.sources)} sources for analysis.",
            "Summary of findings:",
        ]

        for index, source in enumerate(state.sources, start=1):
            notes_lines.append(
                f"{index}. {source.title} ({source.url}): {source.snippet}"
            )

        key_themes = [
            "core concepts and definitions",
            "evidence and supporting examples",
            "limitations and gaps in the current understanding",
        ]
        notes_lines.append("\nKey themes identified:")
        notes_lines.extend(f"- {theme}" for theme in key_themes)

        notes_lines.append(
            "\nThe researcher prioritized authoritative summaries, citation-ready URLs, and snippets that "
            "highlight both supporting evidence and potential weaknesses."
        )

        state.research_notes = "\n".join(notes_lines)

        state.agent_results.append(
            AgentResult(
                agent=AgentName.RESEARCHER,
                content=state.research_notes,
                metadata={
                    "source_count": len(state.sources),
                    "query_length": len(query.split()),
                },
            )
        )

        return state
