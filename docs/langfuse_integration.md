# Langfuse Integration Guide

This application includes built-in observability and tracing with **Langfuse**, following production best practices.

## What is Langfuse?

Langfuse is an open-source LLM observability platform that provides:

- **End-to-end tracing**: Track execution flow across multi-agent systems
- **Latency metrics**: Monitor performance of each agent and operation
- **Cost tracking**: Estimate and monitor LLM token usage costs
- **Debugging**: Inspect inputs, outputs, and intermediate state at each step
- **Analytics**: Aggregate metrics and identify bottlenecks

## Quick Start

### 1. Get Langfuse Credentials

Sign up for free at **https://cloud.langfuse.com**:

1. Create an account
2. Create a new project
3. Copy your **Public Key** and **Secret Key** from Project Settings

### 2. Configure Environment Variables

Create a `.env` file in the project root and add your Langfuse credentials:

```bash
# Langfuse tracing configuration
LANGFUSE_PUBLIC_KEY=pk_your_public_key_here
LANGFUSE_SECRET_KEY=sk_your_secret_key_here
LANGFUSE_HOST=https://cloud.langfuse.com
```

Alternatively, set environment variables:

```bash
export LANGFUSE_PUBLIC_KEY=pk_...
export LANGFUSE_SECRET_KEY=sk_...
export LANGFUSE_HOST=https://cloud.langfuse.com
```

### 3. Install Langfuse Package

```bash
pip install -e ".[llm]"
```

The `llm` extras group includes `langfuse>=2.35`.

### 4. Run with Tracing

```bash
python -m multi_agent_research_lab.cli multi-agent --query "Your research question"
```

Traces will be automatically sent to Langfuse Cloud during execution.

## Architecture

### Tracing Flow

```
CLI (_init) → initialize_langfuse() 
   ↓
MultiAgentWorkflow.run()
   ├─ trace_span("workflow_execution")
   │  └─ Loop:
   │     ├─ trace_span("supervisor_routing") → SupervisorAgent
   │     └─ trace_span("agent_{route}") → Worker Agent (Researcher, Analyst, Writer, etc.)
   ↓
flush_traces() → Langfuse Cloud
```

### Span Hierarchy

Langfuse automatically organizes traces hierarchically:

```
Trace: workflow_execution
├── Span: supervisor_routing
├── Span: agent_researcher
│   └── (Researcher processes sources)
├── Span: supervisor_routing
├── Span: agent_analyst
│   └── (Analyst creates analysis notes)
├── Span: supervisor_routing
└── Span: agent_writer
    └── (Writer produces final answer)
```

## Key Components

### `initialize_langfuse()`

Located in `src/multi_agent_research_lab/observability/tracing.py`

- Initializes the Langfuse client with provided credentials
- Falls back to local tracing if credentials are missing
- Logs initialization status

```python
initialize_langfuse(
    secret_key=settings.langfuse_secret_key,
    public_key=settings.langfuse_public_key,
    host=settings.langfuse_host,
)
```

### `trace_span()`

Context manager for creating spans:

```python
with trace_span("operation_name", {"key": "value"}):
    # Your code here
    pass
```

Features:
- Automatic timing measurement
- Parent-child span relationships
- Fallback to local tracking if Langfuse unavailable
- Graceful error handling

### `flush_traces()`

Ensures all pending traces are sent before application exit:

```python
finally:
    flush_traces()
```

## Viewing Traces

1. Log in to **https://cloud.langfuse.com**
2. Select your project
3. Navigate to the **Traces** tab
4. Click any trace to inspect:
   - Full execution timeline
   - Input/output at each span
   - Duration and latency metrics
   - Error details if applicable

## Best Practices

### 1. Use Meaningful Span Names

❌ Bad:
```python
with trace_span("run"):
```

✅ Good:
```python
with trace_span("agent_researcher_execute"):
```

### 2. Include Context in Attributes

```python
with trace_span("agent_analyst", {"source_count": len(sources), "query": query}):
```

### 3. Ensure Traces Flush

Always call `flush_traces()` before program exit to avoid losing data:

```python
try:
    result = workflow.run(state)
finally:
    flush_traces()
```

### 4. Handle Missing Credentials Gracefully

The integration automatically falls back to local tracing if credentials are not configured. No code changes required.

### 5. Monitor Production Deployments

For production:
- Use environment variable injection (no hardcoded secrets)
- Monitor trace volumes in Langfuse dashboard
- Set alerts for high latency or error rates
- Archive old traces periodically

## Troubleshooting

### Traces Not Appearing in Langfuse Cloud

**Issue**: Traces are not showing up after running the workflow.

**Solutions**:
1. Verify credentials are correct in `.env`
2. Check `LANGFUSE_HOST` is set to `https://cloud.langfuse.com`
3. Ensure `flush_traces()` is called before program exit
4. Check network connectivity to Langfuse Cloud
5. Review application logs for errors

```bash
LOG_LEVEL=DEBUG python -m multi_agent_research_lab.cli multi-agent --query "test"
```

### "Langfuse library not installed"

**Solution**: Install the `llm` extras:

```bash
pip install -e ".[llm]"
```

### Performance Impact

Langfuse adds minimal overhead (<5% latency impact):
- Spans are created asynchronously
- Batching reduces network calls
- Fallback to local tracing is lightweight

## Advanced Configuration

### Custom Host (Self-Hosted Langfuse)

For self-hosted Langfuse deployments:

```bash
LANGFUSE_HOST=https://your-langfuse-instance.com
```

### Disabling Tracing

To run without tracing:

```bash
unset LANGFUSE_PUBLIC_KEY
unset LANGFUSE_SECRET_KEY
python -m multi_agent_research_lab.cli multi-agent --query "test"
```

Traces will fall back to local in-memory tracking.

## Integration Patterns

### Pattern 1: Trace Agent Execution

Each agent run is automatically wrapped in a span that captures:
- Agent name
- Input state
- Output state
- Execution time
- Errors (if any)

### Pattern 2: Supervisor Routing Decisions

Each supervisor decision is traced:
- Which route was chosen
- Why it was chosen (via attributes)
- Time to make decision

### Pattern 3: Workflow Orchestration

The entire workflow is a single trace containing sub-spans for each:
- Supervisor iteration
- Agent execution
- State transitions

## Extending Tracing

To add custom tracing to new agents or workflows:

```python
from multi_agent_research_lab.observability.tracing import trace_span

class CustomAgent(BaseAgent):
    def run(self, state: ResearchState) -> ResearchState:
        with trace_span(f"agent_{self.name}", {
            "input_query": state.request.query,
            "sources_count": len(state.sources),
        }):
            # Your agent logic
            state.custom_field = process_data(state)
        return state
```

## References

- [Langfuse Documentation](https://langfuse.com/docs)
- [Langfuse Python SDK](https://langfuse.com/docs/sdk/python)
- [OpenTelemetry Integration](https://langfuse.com/docs/integrations/opentelemetry)
