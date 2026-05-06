"""Benchmark skeleton for single-agent vs multi-agent."""

import re
from time import perf_counter
from typing import Callable

from multi_agent_research_lab.core.schemas import BenchmarkMetrics
from multi_agent_research_lab.core.state import ResearchState


Runner = Callable[[str], ResearchState]


def _estimate_cost(text: str) -> float:
    tokens = max(1, len(text.split()))
    return round(tokens * 0.000015, 6)


def _score_quality(state: ResearchState) -> float:
    score = 4.0
    if state.final_answer:
        score += 2.0
    if state.sources:
        score += 1.5
    if state.analysis_notes:
        score += 1.5
    if state.errors:
        score -= min(2.0, len(state.errors) * 0.75)
    citation_hits = re.search(r"\[[0-9]+\]|https?://|source", state.final_answer or "", re.IGNORECASE)
    if citation_hits:
        score += 0.75
    if len(state.route_history) > 4:
        score -= 0.25
    return max(0.0, min(10.0, round(score, 1)))


def _summarize_notes(state: ResearchState) -> str:
    details: list[str] = []
    if state.errors:
        details.append(f"Error rate: {len(state.errors)} issue{'s' if len(state.errors) != 1 else ''} detected.")
    if state.sources:
        details.append(f"Citation coverage: {len(state.sources)} source(s) available.")
    else:
        details.append("Citation coverage: no sources collected.")
    if state.final_answer:
        has_citation = bool(re.search(r"\[[0-9]+\]|https?://|source", state.final_answer, re.IGNORECASE))
        details.append(
            "Final answer includes citation-like references." if has_citation else
            "Final answer does not include explicit citations."
        )
    else:
        details.append("No final answer was produced.")
    details.append(f"Route length: {len(state.route_history)} step(s).")
    return " ".join(details)


def run_benchmark(run_name: str, query: str, runner: Runner) -> tuple[ResearchState, BenchmarkMetrics]:
    """Measure latency and return a benchmark metric object."""

    started = perf_counter()
    state = runner(query)
    latency = perf_counter() - started
    estimated_cost = _estimate_cost(state.final_answer or "")
    quality = _score_quality(state)
    notes = _summarize_notes(state)

    metrics = BenchmarkMetrics(
        run_name=run_name,
        latency_seconds=latency,
        estimated_cost_usd=estimated_cost,
        quality_score=quality,
        notes=notes,
    )
    return state, metrics
