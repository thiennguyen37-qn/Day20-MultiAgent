"""LLM client abstraction.

Production note: agents should depend on this interface instead of importing an SDK directly.
"""

import logging
from dataclasses import dataclass
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.observability.tracing import trace_span

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMResponse:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None


class LLMClient:
    """Provider-agnostic LLM client with NVIDIA NIM integration."""

    def __init__(self) -> None:
        """Initialize LLM client with configuration."""
        self.settings = get_settings()
        self._client = None
        if self.settings.nvidia_api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(
                    api_key=self.settings.nvidia_api_key,
                    base_url="https://integrate.api.nvidia.com/v1",
                )
            except ImportError:
                logger.warning("OpenAI library not installed. Install with: pip install openai")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Return a model completion from NVIDIA NIM API with retry logic.

        Args:
            system_prompt: System context for the model
            user_prompt: User question or request

        Returns:
            LLMResponse with content and token usage

        Raises:
            StudentTodoError: If NVIDIA client not configured
            Exception: If API call fails after retries
        """

        if not self._client:
            raise StudentTodoError(
                "NVIDIA client not configured. Set NVIDIA_API_KEY environment variable."
            )

        with trace_span(
            "llm_complete",
            {
                "model": self.settings.nvidia_model,
                "system_length": len(system_prompt),
                "user_length": len(user_prompt),
            },
        ):
            try:
                response = self._client.chat.completions.create(
                    model=self.settings.nvidia_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.7,
                    max_tokens=1000,
                    timeout=30.0,
                )

                content = response.choices[0].message.content or ""
                input_tokens = response.usage.prompt_tokens if response.usage else None
                output_tokens = response.usage.completion_tokens if response.usage else None

                cost_usd = self._calculate_cost(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    model=self.settings.nvidia_model,
                )

                logger.info(
                    f"LLM completion: {self.settings.nvidia_model}, "
                    f"tokens in/out: {input_tokens}/{output_tokens}, cost: ${cost_usd:.6f}"
                )

                return LLMResponse(
                    content=content,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost_usd=cost_usd,
                )

            except Exception as e:
                logger.error(f"LLM API error: {e}")
                raise

    @staticmethod
    def _calculate_cost(
        input_tokens: int | None,
        output_tokens: int | None,
        model: str,
    ) -> float:
        """Calculate estimated cost based on token usage."""

        pricing = {
            "openai/gpt-oss-120b": {"input": 0.00015, "output": 0.0006},
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
            "gpt-4o": {"input": 0.005, "output": 0.015},
            "gpt-4-turbo": {"input": 0.01, "output": 0.03},
            "gpt-4": {"input": 0.03, "output": 0.06},
            "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        }

        rates = pricing.get(model, pricing["gpt-4o-mini"])

        cost = 0.0
        if input_tokens:
            cost += (input_tokens / 1000.0) * rates["input"]
        if output_tokens:
            cost += (output_tokens / 1000.0) * rates["output"]

        return round(cost, 6)