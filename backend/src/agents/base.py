"""Base abstractions for all AI agents in the system.

Every agent inherits from BaseAgent, which provides:
- A structured message history
- A uniform `run()` interface
- Provider-agnostic config (swap Anthropic ↔ OpenAI without touching callers)
"""

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class AgentRole(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class AgentMessage(BaseModel):
    """A single turn in an agent conversation."""

    role: AgentRole
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    """Structured output from an agent run."""

    content: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    finish_reason: str = "end_turn"
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class BaseAgent(ABC):
    """Abstract base class for all agents.

    Subclasses implement `run()` and optionally override `_build_messages()`
    to shape the prompt before it hits the LLM.

    Usage::

        class MyAgent(BaseAgent):
            async def run(self, prompt: str, **kwargs) -> AgentResponse:
                messages = self._build_messages(prompt)
                # ... call LLM
    """

    def __init__(
        self,
        system_prompt: str,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.7,
    ) -> None:
        from src.config.settings import settings

        self.system_prompt = system_prompt
        self.model = model or settings.DEFAULT_MODEL
        self.max_tokens = max_tokens or settings.AGENT_MAX_TOKENS
        self.temperature = temperature
        self._history: list[AgentMessage] = []

    def _build_messages(
        self,
        user_input: str,
        extra_context: str | None = None,
    ) -> list[dict[str, str]]:
        """Build the message list to send to the LLM.

        Combines history + optional context + new user input.
        """
        messages: list[dict[str, str]] = []

        # Include rolling history
        for msg in self._history:
            messages.append({"role": msg.role, "content": msg.content})

        # Inject extra context as a preceding user message if provided
        if extra_context:
            messages.append({"role": "user", "content": f"Context:\n{extra_context}"})
            messages.append({"role": "assistant", "content": "Understood."})

        messages.append({"role": "user", "content": user_input})
        return messages

    def add_to_history(self, role: AgentRole, content: str) -> None:
        self._history.append(AgentMessage(role=role, content=content))

    def clear_history(self) -> None:
        self._history.clear()

    @property
    def history(self) -> list[AgentMessage]:
        return list(self._history)

    @abstractmethod
    async def run(self, prompt: str, **kwargs: Any) -> AgentResponse:
        """Execute the agent with the given prompt."""
        ...
