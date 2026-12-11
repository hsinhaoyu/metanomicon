"""Talking to models: the client, and one structured call with a retry.

Both games use this. run_structured is a fresh Agent Framework run whose
answer must validate against a pydantic model and then pass a check of
our own; a failed answer gets one retry with the problem stated.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from .paths import project_home

DEFAULT_MODEL = "claude-sonnet-5-5"
TOOL_OUTPUT_LIMIT = 8_000    # characters of one tool result the agent sees


@dataclass
class AgentConfig:
    character: str                 # a file in the game's prompts/characters/, without .md
    model: str = DEFAULT_MODEL
    provider: str = "anthropic"
    max_tool_calls: int = 12
    time_limit: float = 300.0      # seconds for one request
    max_tokens: int = 8_000
    cache_prompts: bool = True     # Anthropic prompt caching


def make_client(config: AgentConfig) -> Any:
    """An Agent Framework chat client for the seat's provider."""
    limits = {
        # Our own tool wrappers enforce the budget and tell the agent to
        # answer; these are the framework's backstop.
        "max_function_calls": config.max_tool_calls + 2,
        "max_iterations": config.max_tool_calls + 4,
        "max_duration_seconds": config.time_limit,
        # Code Nomic's host answers one query at a time.
        "allow_concurrent_invocation": False,
    }
    if config.provider == "anthropic":
        from agent_framework.anthropic import AnthropicClient

        env_file = project_home() / ".env"
        return AnthropicClient(
            model=config.model,
            function_invocation_configuration=limits,
            env_file_path=str(env_file) if env_file.exists() else None,
        )
    raise ValueError(f"unknown provider {config.provider!r} (known: anthropic)")


def clip(text: str, limit: int = TOOL_OUTPUT_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n;; ... cut: {len(text) - limit} more characters"


def usage(response: Any) -> Any:
    details = getattr(response, "usage_details", None)
    if details is None:
        return None
    try:
        return dict(details)
    except (TypeError, ValueError):
        return str(details)


M = TypeVar("M", bound=BaseModel)


def read_structured(response: Any, model: type[M]) -> tuple[M | None, str | None]:
    try:
        value = response.value
    except (ValidationError, ValueError) as e:
        value, error = None, str(e)
    else:
        error = "no answer"
    if isinstance(value, model):
        return value, None
    # some providers return the JSON as plain text, perhaps fenced
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (response.text or "").strip())
    try:
        return model.model_validate_json(text), None
    except ValidationError as e:
        return None, "answer with one JSON object of the requested shape; " + clip(str(e or error), 400)


async def run_structured(client: Any, instructions: str, prompt: str, model: type[M], *,
                         name: str, tools: list[Any] | None = None, max_tokens: int = 8_000,
                         cache: bool = True,
                         check: Callable[[M], str | None] = lambda answer: None,
                         log: Callable[..., None] = lambda event, **fields: None) -> M | None:
    from agent_framework import Agent

    system: Any = ([{"type": "text", "text": instructions, "cache_control": {"type": "ephemeral"}}]
                   if cache else instructions)
    agent = Agent(client, system, name=name, tools=tools or [])
    session = agent.create_session()
    options: dict[str, Any] = {"response_format": model, "max_tokens": max_tokens}
    if cache:
        options["cache_control"] = {"type": "ephemeral"}
    message = prompt
    log("prompt", prompt=prompt)
    for attempt in (1, 2):
        response = await agent.run(message, session=session, options=options)
        answer, problem = read_structured(response, model)
        if answer is not None:
            problem = check(answer)
        log("answer", attempt=attempt, text=response.text, problem=problem, usage=usage(response))
        if answer is not None and problem is None:
            return answer
        message = f"Your answer could not be used: {problem}. Answer again."
    return None
