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


class ServiceUnavailable(RuntimeError):
    """The model API refused a request for a reason that applies to every
    request (no credit, a bad key, no permission). The game stops and can be
    resumed; no seat is given a default answer for it."""


# Phrases in the API's error messages that mean the account, not the
# request, is the problem (prose11 stopped on the first one).
_ACCOUNT_ERRORS = ("credit balance is too low", "invalid x-api-key", "authentication_error",
                   "permission_error", "billing", "api key")


def is_account_error(error: BaseException) -> bool:
    """Whether an error, or one it was raised from, says the account cannot
    make requests at all."""
    seen: set[int] = set()
    stack: list[BaseException | None] = [error]
    while stack:
        e = stack.pop()
        if e is None or id(e) in seen:
            continue
        seen.add(id(e))
        text = f"{type(e).__name__} {e}".lower()
        if any(phrase in text for phrase in _ACCOUNT_ERRORS):
            return True
        stack += [e.__cause__, e.__context__]
    return False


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
        finish = finish_reason(response)
        answer, problem = read_structured(response, model)
        if answer is not None:
            problem = check(answer)
        elif finish == "content_filter":
            problem = "the model declined to answer"
        elif finish == "length":
            problem = "your answer was cut off at the length limit; answer more briefly"
        log("answer", attempt=attempt, finish=finish, text=response.text, problem=problem,
            usage=usage(response))
        if answer is not None and problem is None:
            return answer
        if finish == "content_filter":
            # Claude Opus 5.5 often declines outright, or stops partway, when
            # the request offers tools (seen in prose7); the same prompt with
            # no tools is answered. So the retry starts afresh without them.
            agent = Agent(client, system, name=name, tools=[])
            session = agent.create_session()
            message = prompt
        else:
            message = f"Your answer could not be used: {problem}. Answer again."
    return None


def finish_reason(response: Any) -> str:
    """Why the model stopped: "stop", "length", "tool_calls", "content_filter" or ""."""
    reason = getattr(response, "finish_reason", None)
    return str(getattr(reason, "value", reason) or "")
