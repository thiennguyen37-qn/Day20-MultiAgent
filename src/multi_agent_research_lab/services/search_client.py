"""Search client abstraction for ResearcherAgent."""

import logging

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.core.schemas import SourceDocument
from multi_agent_research_lab.observability.tracing import trace_span

logger = logging.getLogger(__name__)


class SearchClient:
    """Provider-agnostic search client with Tavily integration."""

    def __init__(self) -> None:
        """Initialize search client with configuration."""
        self.settings = get_settings()
        self._client = None
        if self.settings.tavily_api_key:
            try:
                from tavily import TavilyClient
                self._client = TavilyClient(api_key=self.settings.tavily_api_key)
            except ImportError:
                logger.warning("Tavily library not installed. Install with: pip install tavily-python")

    def search(self, query: str, max_results: int = 5) -> list[SourceDocument]:
        """Search for documents relevant to a query using Tavily or return mock results.

        Args:
            query: Search query string
            max_results: Maximum number of results to return (capped at 10)

        Returns:
            List of SourceDocument objects with title, url, and snippet
        """

        max_results = min(max_results, 10)

        with trace_span(
            "search_query",
            {"query": query, "max_results": max_results},
        ):
            if self._client:
                return self._search_tavily(query, max_results)
            else:
                logger.info("Tavily not configured. Using mock search results.")
                return self._mock_search(query, max_results)

    def _search_tavily(self, query: str, max_results: int) -> list[SourceDocument]:
        """Search using Tavily API."""

        try:
            response = self._client.search(query=query, max_results=max_results)
            results = []

            for result in response.get("results", []):
                source = SourceDocument(
                    title=result.get("title", "Untitled"),
                    url=result.get("url"),
                    snippet=result.get("content", result.get("snippet", "No preview available")),
                    metadata={"source": "tavily"},
                )
                results.append(source)

            logger.info(f"Tavily search for '{query}' returned {len(results)} results.")
            return results

        except Exception as e:
            logger.error(f"Tavily search error: {e}. Falling back to mock results.")
            return self._mock_search(query, max_results)

    def _mock_search(self, query: str, max_results: int) -> list[SourceDocument]:
        """Return mock search results for demonstration."""

        query_lower = query.lower()
        mock_results = {
            "machine learning": [
                {
                    "title": "Machine Learning Fundamentals",
                    "url": "https://example.com/ml-fundamentals",
                    "snippet": "An overview of machine learning concepts, including supervised and unsupervised learning approaches.",
                },
                {
                    "title": "Deep Learning and Neural Networks",
                    "url": "https://example.com/deep-learning",
                    "snippet": "Exploration of neural networks, backpropagation, and modern deep learning architectures.",
                },
                {
                    "title": "ML Model Evaluation and Metrics",
                    "url": "https://example.com/ml-metrics",
                    "snippet": "Understanding precision, recall, F1 score, and other evaluation metrics for classification and regression models.",
                },
            ],
            "artificial intelligence": [
                {
                    "title": "AI Systems Overview",
                    "url": "https://example.com/ai-systems",
                    "snippet": "A comprehensive look at AI systems, their capabilities, limitations, and real-world applications.",
                },
                {
                    "title": "Natural Language Processing",
                    "url": "https://example.com/nlp",
                    "snippet": "Introduction to NLP techniques, including tokenization, embeddings, transformers, and language models.",
                },
                {
                    "title": "Computer Vision Basics",
                    "url": "https://example.com/cv",
                    "snippet": "Foundational concepts in computer vision including image processing, feature detection, and object recognition.",
                },
            ],
        }

        default_results = [
            {
                "title": f"Research on {query}",
                "url": f"https://example.com/research-{query.replace(' ', '-').lower()}",
                "snippet": f"A detailed exploration of {query}, covering key concepts, current research, and practical applications.",
            },
            {
                "title": f"Introduction to {query}",
                "url": f"https://example.com/intro-{query.replace(' ', '-').lower()}",
                "snippet": f"Beginner-friendly guide to understanding {query} with foundational principles and terminology.",
            },
            {
                "title": f"Advanced Topics in {query}",
                "url": f"https://example.com/advanced-{query.replace(' ', '-').lower()}",
                "snippet": f"Deep dive into advanced aspects of {query} including recent developments and best practices.",
            },
        ]

        for keyword in mock_results:
            if keyword in query_lower:
                selected = mock_results[keyword]
                break
        else:
            selected = default_results

        results = [
            SourceDocument(
                title=item["title"],
                url=item["url"],
                snippet=item["snippet"],
                metadata={"source": "mock"},
            )
            for item in selected[:max_results]
        ]

        logger.debug(f"Generated {len(results)} mock search results for '{query}'.")
        return results
