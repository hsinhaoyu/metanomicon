"""Talking to models: the client, and one structured call with a retry.

Both games use this. run_structured is a fresh Agent Framework run whose
answer must validate against a pydantic model and then pass a check of
our own; a failed answer gets one retry with the problem stated.
"""

from __future__ import annotations

import asyncio
import inspect
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from .models import BUILTIN_DEFAULTS, default_model, resolve

DEFAULT_MODEL = BUILTIN_DEFAULTS["model"]   # when models.toml names no default
TOOL_OUTPUT_LIMIT = 8_000    # characters of one tool result the agent sees


class ServiceUnavailable(RuntimeError):
    """The model API refused a request for a reason that applies to every
    request (no credit, a bad key, no permission). The game stops and can be
    resumed; no seat is given a default answer for it."""


# Phrases in the providers' error messages that mean the account, not the
# request, is the problem (prose11 stopped on the first one).
_ACCOUNT_ERRORS = ("credit balance is too low", "invalid x-api-key", "authentication_error",
                   "permission_error", "billing", "api key", "insufficient_quota",
                   "exceeded your current quota", "az login")
# HTTP statuses that mean the same, whatever the provider's wording:
# unauthorized, payment required, forbidden.
_ACCOUNT_STATUSES = (401, 402, 403)
# Azure sign-in failures: not signed in, or the token was refused.
_ACCOUNT_ERROR_TYPES = ("ClientAuthenticationError", "CredentialUnavailableError")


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
        if type(e).__name__ in _ACCOUNT_ERROR_TYPES:
            return True
        if getattr(e, "status_code", None) in _ACCOUNT_STATUSES:
            return True
        text = f"{type(e).__name__} {e}".lower()
        if any(phrase in text for phrase in _ACCOUNT_ERRORS):
            return True
        stack += [e.__cause__, e.__context__]
    return False


@dataclass
class AgentConfig:
    character: str                 # a file in the game's prompts/characters/, without .md
    # PROVIDER/MODEL, an alias or a bare claude-... name: see common/models.py
    model: str = field(default_factory=default_model)
    max_tool_calls: int = 12
    time_limit: float = 300.0      # seconds for one request
    max_tokens: int = 8_000
    cache_prompts: bool = True     # prompt caching, where the provider has it

    def caching(self) -> bool:
        """Whether this seat's requests mark the prompt for caching."""
        return self.cache_prompts and resolve(self.model).caching


def make_client(config: AgentConfig) -> Any:
    """An Agent Framework chat client for the seat's model, from its provider."""
    limits = {
        # Our own tool wrappers enforce the budget and tell the agent to
        # answer; these are the framework's backstop.
        "max_function_calls": config.max_tool_calls + 2,
        "max_iterations": config.max_tool_calls + 4,
        "max_duration_seconds": config.time_limit,
        # Code Nomic's host answers one query at a time.
        "allow_concurrent_invocation": False,
    }
    choice = resolve(config.model)
    return choice.handler.client(choice, limits)


T = TypeVar("T")


async def close_client(client: Any) -> None:
    """Close a chat client's connections, if it has a close method."""
    close = getattr(client, "close", None)
    if close is None:
        return
    try:
        result = close()
        if inspect.isawaitable(result):
            await result
    except Exception:  # closing is tidying up: never let it cost an answer
        pass


def run_request(client: Any, work: Callable[[Any], Awaitable[T]], timeout: float) -> T:
    """Run work(client) on a new event loop, within timeout, and close the
    client on that same loop. A client left open is closed later by the
    garbage collector, after its loop has gone, and prints "Event loop is
    closed" tracebacks."""
    async def go() -> T:
        try:
            return await asyncio.wait_for(work(client), timeout)
        finally:
            await close_client(client)
    return asyncio.run(go())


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
                         cache: bool = True, log_instructions: bool = False,
                         check: Callable[[M], str | None] = lambda answer: None,
                         log: Callable[..., None] = lambda event, **fields: None) -> M | None:
    """One request: the answer, validated and passed by check, or None after
    a failed retry. check may also tidy the answer in place. cache marks the
    prompt for prompt caching (Claude's cache_control), so pass it only for
    models whose provider has it: AgentConfig.caching() says."""
    from agent_framework import Agent

    system: Any = ([{"type": "text", "text": instructions, "cache_control": {"type": "ephemeral"}}]
                   if cache else instructions)
    agent = Agent(client, system, name=name, tools=tools or [])
    session = agent.create_session()
    options: dict[str, Any] = {"response_format": model, "max_tokens": max_tokens}
    if cache:
        options["cache_control"] = {"type": "ephemeral"}
    message = prompt
    log("prompt", **({"instructions": instructions} if log_instructions else {}), prompt=prompt)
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
            message = f"Your answer could not be used: {problem}. Answer the same request again."
    return None


def finish_reason(response: Any) -> str:
    """Why the model stopped: "stop", "length", "tool_calls", "content_filter" or ""."""
    reason = getattr(response, "finish_reason", None)
    return str(getattr(reason, "value", reason) or "")
