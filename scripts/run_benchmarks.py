#!/usr/bin/env python3
"""Benchmark script to compare single-agent vs multi-agent performance."""

import time
from multi_agent_research_lab.cli import baseline, multi_agent
from multi_agent_research_lab.evaluation.benchmark import run_benchmark
from multi_agent_research_lab.evaluation.report import render_markdown_report
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow


def benchmark_runner(query: str) -> ResearchState:
    """Run multi-agent workflow and return state."""
    state = ResearchState(request=ResearchQuery(query=query))
    workflow = MultiAgentWorkflow()
    return workflow.run(state)


def main():
    """Run benchmarks and generate report."""

    # Test queries for benchmarking
    queries = [
        "Explain how machine learning algorithms work",
        "What are the benefits of multi-agent systems?",
        "How do neural networks process information?",
    ]

    print("🚀 Running Multi-Agent Research Lab Benchmarks")
    print("=" * 60)

    all_metrics = []

    for i, query in enumerate(queries, 1):
        print(f"\n📊 Benchmark {i}/3: {query[:50]}...")
        print("-" * 40)

        # Run baseline (simplified - would need proper state capture)
        print("⏱️  Running baseline...")
        start = time.time()
        try:
            baseline(query)
            baseline_time = time.time() - start
            print(f"   Baseline time: {baseline_time:.2f}s")
        except Exception as e:
            print(f"❌ Baseline failed: {e}")
            continue

        # Run multi-agent benchmark
        print("🤖 Running multi-agent...")
        start = time.time()
        try:
            state, metrics = run_benchmark(f"multi-agent-{i}", query, benchmark_runner)
            multi_time = time.time() - start
            print(f"   Multi-agent time: {multi_time:.2f}s")
            print(f"   Quality Score: {metrics.quality_score}/10")
            print(f"   Estimated Cost: ${metrics.estimated_cost_usd or 0:.4f}")
            all_metrics.append(metrics)
        except Exception as e:
            print(f"❌ Multi-agent failed: {e}")
            continue

    # Generate report
    if all_metrics:
        print("\n📝 Generating benchmark report...")
        report = render_markdown_report(all_metrics)

        with open("reports/benchmark_report.md", "w", encoding="utf-8") as f:
            f.write(report)

        print("✅ Report saved to reports/benchmark_report.md")
        print("\n📈 Key Findings:")
        print(f"   - Total runs: {len(all_metrics)}")
        if all_metrics:
            avg_quality = sum(m.quality_score or 0 for m in all_metrics) / len(all_metrics)
            avg_cost = sum(m.estimated_cost_usd or 0 for m in all_metrics) / len(all_metrics)
            print(f"   Average Quality: {avg_quality:.1f}/10")
            print(f"   Average Cost: ${avg_cost:.4f}")
    else:
        print("❌ No successful benchmarks to report")


if __name__ == "__main__":
    main()