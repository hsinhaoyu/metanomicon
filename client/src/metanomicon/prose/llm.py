"""One structured model call, with prompt caching and one retry.

Both the Clerk and the agent seats use this: a fresh Agent Framework run
whose answer must validate against a pydantic model and then pass a
check of our own. A failed answer gets one retry with the problem stated.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..agents import _usage, clip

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
        log("answer", attempt=attempt, text=response.text, problem=problem, usage=_usage(response))
        if answer is not None and problem is None:
            return answer
        message = f"Your answer could not be used: {problem}. Answer again."
    return None
