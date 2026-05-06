"""Tracing hooks with Langfuse integration.

Provides optional Langfuse tracing for multi-agent workflows. Falls back to
local span tracking when Langfuse credentials are not configured.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from typing import Any

logger = logging.getLogger(__name__)

_langfuse_client = None
_trace_stack: list[Any] = []


def initialize_langfuse(secret_key: str | None, public_key: str | None, host: str) -> None:
    """Initialize Langfuse client if credentials are provided."""

    global _langfuse_client
    if not secret_key or not public_key:
        logger.info("Langfuse credentials not configured. Running with local tracing only.")
        return

    try:
        from langfuse import Langfuse

        _langfuse_client = Langfuse(
            secret_key=secret_key,
            public_key=public_key,
            host=host,
        )
        logger.info("Langfuse initialized successfully.")
    except ImportError:
        logger.warning("Langfuse library not installed. Install with: pip install langfuse")
    except Exception as e:
        logger.warning(f"Failed to initialize Langfuse: {e}. Continuing with local tracing.")


@contextmanager
def trace_span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
    started = perf_counter()
    span: dict[str, Any] = {"name": name, "attributes": attributes or {}, "duration_seconds": None}
    langfuse_span = None

    if _langfuse_client:
        try:
            if not _trace_stack:
                # Tạo root trace nếu chưa có
                root = _langfuse_client.trace(
                    name=name,
                    input=attributes or {},
                )
                _trace_stack.append(root)
                langfuse_span = root.span(name=name, input=attributes or {})
            else:
                parent = _trace_stack[-1]
                langfuse_span = parent.span(name=name, input=attributes or {})
            
            _trace_stack.append(langfuse_span)
        except Exception as e:
            logger.debug(f"Failed to create Langfuse trace: {e}")

    try:
        yield span
    finally:
        span["duration_seconds"] = perf_counter() - started
        if langfuse_span:
            try:
                langfuse_span.end(output={"duration_seconds": span["duration_seconds"]})
                _trace_stack.pop()
            except Exception as e:
                logger.debug(f"Failed to end Langfuse trace: {e}")


def flush_traces() -> None:
    """Flush pending Langfuse events."""

    if _langfuse_client:
        try:
            _langfuse_client.flush()
        except Exception as e:
            logger.warning(f"Failed to flush Langfuse: {e}")
