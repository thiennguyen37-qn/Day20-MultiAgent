"""Benchmark report rendering."""

from datetime import datetime

from multi_agent_research_lab.core.schemas import BenchmarkMetrics


def render_markdown_report(metrics: list[BenchmarkMetrics]) -> str:
    """Render benchmark metrics to markdown."""

    title = ["# Benchmark Report", "", f"Generated: {datetime.utcnow():%Y-%m-%d %H:%M:%S} UTC", ""]
    if not metrics:
        return "\n".join(title + ["No benchmark metrics are available.", ""])

    table = ["## Summary", "", "| Run | Latency (s) | Cost (USD) | Quality | Notes |", "|---|---:|---:|---:|---:|"]
    durations = []
    costs = []
    qualities = []

    for item in metrics:
        cost = "" if item.estimated_cost_usd is None else f"{item.estimated_cost_usd:.4f}"
        quality = "" if item.quality_score is None else f"{item.quality_score:.1f}"
        table.append(f"| {item.run_name} | {item.latency_seconds:.2f} | {cost} | {quality} | {item.notes} |")
        durations.append(item.latency_seconds)
        if item.estimated_cost_usd is not None:
            costs.append(item.estimated_cost_usd)
        if item.quality_score is not None:
            qualities.append(item.quality_score)

    overall_lines = ["", "## Metrics Overview", ""]
    overall_lines.append(f"- Runs: {len(metrics)}")
    overall_lines.append(f"- Fastest latency: {min(durations):.2f}s")
    overall_lines.append(f"- Slowest latency: {max(durations):.2f}s")
    overall_lines.append(f"- Average latency: {sum(durations) / len(durations):.2f}s")
    if costs:
        overall_lines.append(f"- Estimated cost range: ${min(costs):.4f} to ${max(costs):.4f}")
        overall_lines.append(f"- Average estimated cost: ${sum(costs) / len(costs):.4f}")
    if qualities:
        overall_lines.append(f"- Average quality score: {sum(qualities) / len(qualities):.1f} / 10")
        overall_lines.append(f"- Highest quality score: {max(qualities):.1f} / 10")
        overall_lines.append(f"- Lowest quality score: {min(qualities):.1f} / 10")

    note_lines = ["", "## Run Notes", ""]
    for item in metrics:
        note = item.notes.strip() if item.notes else "No notes provided."
        note_lines.append(f"### {item.run_name}")
        note_lines.append("""
""")
        note_lines.append(f"{note}")
        note_lines.append("")

    extra = [
        "", "## Observations", "",
        "- Use the comparison table above to identify whether the multi-agent run improves quality at the cost of additional latency.",
        "- Verify source citation coverage and error summaries in the notes for each run.",
        "- Replace this report with screenshots or trace links when available.",
        "",
        "## Next Steps", "",
        "- Add charts or visualizations if rendering to HTML.",
        "- Include agent trace links and detailed per-step diagnostics.",
    ]

    return "\n".join(title + overall_lines + table + note_lines + extra) + "\n"
