"""General-purpose conversational agent backed by Anthropic Claude."""

from typing import Any

from src.agents.base import AgentResponse, AgentRole, BaseAgent
from src.config.settings import settings


class ChatAgent(BaseAgent):
    """Conversational agent using the Anthropic Messages API.

    Maintains a rolling message history so follow-up questions have context.

    Usage::

        agent = ChatAgent(system_prompt="You are a helpful startup advisor.")
        response = await agent.run("How should I validate my business idea?")
        print(response.content)
    """

    DEFAULT_SYSTEM = (
        "You are a helpful, concise assistant. "
        "Answer clearly and accurately. If you don't know something, say so."
    )

    def __init__(
        self,
        system_prompt: str = DEFAULT_SYSTEM,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.7,
    ) -> None:
        super().__init__(
            system_prompt=system_prompt,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    async def run(self, prompt: str, **kwargs: Any) -> AgentResponse:
        """Run the agent with a user prompt.

        Args:
            prompt: The user's message.
            **kwargs: Extra options passed to the Anthropic client
                      (e.g., stream=True, extra_context="...").

        Returns:
            AgentResponse with content, token counts, and model used.

        Raises:
            RuntimeError: If ANTHROPIC_API_KEY is not configured.
        """
        if not settings.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. "
                "Add it to backend/.env to use AI agents."
            )

        try:
            import anthropic
        except ImportError:
            raise RuntimeError(
                "The 'anthropic' package is not installed. "
                "Run: pip install anthropic"
            )

        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        messages = self._build_messages(
            prompt,
            extra_context=kwargs.get("extra_context"),
        )

        response = await client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.system_prompt,
            messages=messages,  # type: ignore[arg-type]
            thinking={"type": "adaptive"},
        )

        # Extract text from response
        content = ""
        for block in response.content:
            if block.type == "text":
                content = block.text
                break

        # Update history so follow-up turns retain context
        self.add_to_history(AgentRole.USER, prompt)
        self.add_to_history(AgentRole.ASSISTANT, content)

        return AgentResponse(
            content=content,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            finish_reason=response.stop_reason or "end_turn",
        )
