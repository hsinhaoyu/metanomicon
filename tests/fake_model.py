"""A fake model client for tests: it plays a script, and no model API is called.

Each step of the script is either a tool call (name, arguments) or a
final answer (a dict).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any

from agent_framework import (
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    Content,
    FunctionInvocationLayer,
    Message,
)

from metanomicon.common.llm import AgentConfig

# A step is a tool call (name, arguments) or a final answer (a dict).
Step = tuple[str, dict] | dict


class FakeClient(FunctionInvocationLayer, ChatMiddlewareLayer, BaseChatClient):
    """Answers from a list of steps, shared across requests, and records
    every message list it was sent."""

    def __init__(self, steps: list[Step], seen: list[list[Message]],
                 function_invocation_configuration: dict | None = None) -> None:
        super().__init__(function_invocation_configuration=function_invocation_configuration)
        self.steps = steps
        self.seen = seen

    def _inner_get_response(self, *, messages: Sequence[Message], stream: bool,
                            options: Any, **kwargs: Any) -> Any:
        async def respond() -> ChatResponse:
            instructions = options.get("instructions") if options else None
            if isinstance(instructions, list):  # system blocks, for prompt caching
                instructions = "\n\n".join(b["text"] for b in instructions)
            self.seen.append(([Message("system", [instructions])] if instructions else [])
                             + list(messages))
            step = self.steps.pop(0) if self.steps else {"reply": "pass"}
            if isinstance(step, tuple):
                name, arguments = step
                content = Content.from_function_call(
                    call_id=f"call{len(self.seen)}", name=name, arguments=arguments)
                return ChatResponse(messages=Message("assistant", [content]))
            return ChatResponse(messages=Message("assistant", [json.dumps(step)]))
        return respond()


def fake_factory(steps: list[Step], seen: list[list[Message]]) -> Callable[[AgentConfig], Any]:
    def factory(config: AgentConfig) -> FakeClient:
        return FakeClient(steps, seen, {"max_function_calls": config.max_tool_calls + 2,
                                        "allow_concurrent_invocation": False})
    return factory


def texts(messages: list[Message]) -> str:
    return "\n".join(m.text for m in messages)


def tool_results(messages: list[Message]) -> list[str]:
    return [str(c.result) for m in messages for c in m.contents
            if c.type == "function_result"]
