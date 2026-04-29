"""Typed tool definition for Anthropic tool-use."""

from typing import Any

from pydantic import BaseModel


class ToolDefinition(BaseModel):
    """Represents a tool that can be given to an LLM agent."""

    name: str
    description: str
    input_schema: dict[str, Any]

    def to_anthropic(self) -> dict[str, Any]:
        """Serialize to the format expected by the Anthropic Messages API."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }
