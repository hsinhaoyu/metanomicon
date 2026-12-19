"""Seats for Prose Nomic: who answers the Clerk's requests.

A request is a dict: seat, kind, text, limit, turn. A seat answers with
a dict: reply (plain text) and dispute (a call for judgment, or "").
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from ..common.llm import (AgentConfig, ServiceUnavailable, clip, is_account_error, make_client,
                          run_request, run_structured)
from ..common.memory import AgentFiles
from ..common.paths import prose_nomic_home
from ..common.prompts import load_instructions
from .game import ProseGame

RECORD_LIMIT = 20_000      # characters: about the last two or three whole turns

DEFAULT_REPLIES = {"action": "pass", "message": "none", "debate": "(silent)",
                   "vote": "against", "judgment": "I decline to judge.", "reading": "(no reading)",
                   "other": "(no answer)"}

_MESSAGE = re.compile(r"\s*to\s+([\w-]+)\s*:\s*(.+)", re.S | re.I)


def parse_message(reply: str, sender: str, seats: list[str]) -> tuple[str, str] | None:
    """A message reply, "to NAME: text", as (recipient, text); None for
    "none" or anything that is not a message to another seat."""
    match = _MESSAGE.fullmatch(reply.strip())
    if not match or match.group(1) not in seats or match.group(1) == sender:
        return None
    text = match.group(2).strip()
    return (match.group(1), text) if text else None


class ProseSeat:
    name: str

    def respond(self, request: dict, game: ProseGame) -> dict:
        raise NotImplementedError

    def receive_private(self, text: str, turn: int | None) -> None:
        """A private message for this seat alone."""


class ScriptedProseSeat(ProseSeat):
    """Answers from a script: kind -> list of replies (used in order) or a
    function of the request. Anything else gets the default reply."""

    def __init__(self, name: str, script: dict[str, Any] | None = None) -> None:
        self.name = name
        self.script = {k: (list(v) if isinstance(v, list) else v) for k, v in (script or {}).items()}
        self.received: list[str] = []

    def respond(self, request: dict, game: ProseGame) -> dict:
        kind = request["kind"]
        answer = self.script.get(kind)
        if callable(answer):
            reply = answer(request)
        elif isinstance(answer, list) and answer:
            reply = answer.pop(0)
        else:
            reply = DEFAULT_REPLIES.get(kind, "(no answer)")
        return reply if isinstance(reply, dict) else {"reply": reply, "dispute": ""}

    def receive_private(self, text: str, turn: int | None) -> None:
        self.received.append(text)


class HumanProseSeat(ProseSeat):
    """A person at the terminal. A line starting with "dispute:" calls for
    judgment; an empty line ends a multi-line answer."""

    def __init__(self, name: str, input_fn: Callable[[str], str] = input,
                 output_fn: Callable[[str], None] = print) -> None:
        self.name = name
        self.input = input_fn
        self.output = output_fn

    def respond(self, request: dict, game: ProseGame) -> dict:
        self.output(f"\n== {self.name}: {request['kind']} (turn {request.get('turn')}) ==")
        self.output(request["text"])
        self.output("(answer; end with an empty line. 'rules' shows the rules, "
                    "'dispute: ...' calls for judgment)")
        lines: list[str] = []
        dispute = ""
        while True:
            # end of input (Ctrl-D, or stdin closed) stops the game, as Ctrl-C
            # does, rather than answering for the player
            line = self.input(f"{self.name}> ")
            if not line.strip():
                if lines:
                    break
                continue
            if line.strip() == "rules":
                self.output(game.rules_in_effect())
            elif line.strip().lower().startswith("dispute:"):
                dispute = line.split(":", 1)[1].strip()
            else:
                lines.append(line)
        reply = "\n".join(lines).strip() or DEFAULT_REPLIES.get(request["kind"], "(no answer)")
        return {"reply": reply, "dispute": dispute}


# -- AI seats ------------------------------------------------------------------

class ProseAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reply: str = Field(description="Your answer to the request, in plain English.")
    note: str = Field(default="", description="A private note to your future self. Empty for none.")
    dispute: str = Field(default="", description="A call for judgment, with your claim. Empty for none.")


def load_prose_instructions(config: AgentConfig) -> str:
    """The system prompt: Prose Nomic's guide, then the character."""
    return load_instructions(prose_nomic_home() / "prompts", config.character,
                             {"max_tool_calls": str(config.max_tool_calls)})


class ProseAgentSeat(ProseSeat):
    """A seat played by an Agent Framework agent, as in Code Nomic: a
    fresh run per request, a private notebook, received messages, and the
    record. There is no code to run."""

    def __init__(self, name: str, config: AgentConfig,
                 client_factory: Callable[[AgentConfig], Any] = make_client,
                 output: Callable[[str], None] = print) -> None:
        self.name = name
        self.config = config
        self.instructions = load_prose_instructions(config)
        self.client_factory = client_factory
        self.output = output
        self.game: ProseGame | None = None
        self._first_shown: int | None = None   # the first turn the last prompt showed
        self._request: dict = {}
        self._calls = 0

    def files(self) -> AgentFiles | None:
        return AgentFiles(self.game.directory, self.name) if self.game else None

    def receive_private(self, text: str, turn: int | None) -> None:
        if files := self.files():
            files.add_message(turn, text)

    def log(self, event: str, **fields: Any) -> None:
        if files := self.files():
            files.log(turn=self._request.get("turn"), kind=self._request.get("kind"),
                      event=event, model=self.config.model,
                      character=self.config.character, **fields)

    def tools(self) -> list[Any]:
        from agent_framework import tool

        @tool(name="read_record")
        async def read_record(turn: Annotated[int, Field(description=(
                "An earlier turn that your prompt does not show in full."))]) -> str:
            """The full public record of an earlier turn."""
            current = self.game.state["turn"] if self.game else 0
            first = self._first_shown
            # Turns the prompt already holds cost no call: agents asked for
            # the current turn about half the time in prose3 and prose4.
            if turn > current:
                return f"Turn {turn} has not happened yet. This is turn {current}."
            if first is not None and turn >= first:
                return (f"Turn {turn} is already in full in your prompt, which shows turns "
                        f"{first} to {current}. This call was not counted.")
            if self._calls >= self.config.max_tool_calls:
                return "No tool calls left for this request: answer now."
            self._calls += 1
            result = clip(self.game.record_turn(turn) if self.game else "", 8_000)
            self.output(f"   {self.name} · read_record(turn={turn})")
            self.log("tool", tool="read_record", args={"turn": turn}, result=result)
            return result

        return [read_record]

    def prompt(self, request: dict, game: ProseGame) -> str:
        files = AgentFiles(game.directory, self.name)
        record, self._first_shown = game.recent_record(RECORD_LIMIT)
        turn = game.state["turn"]
        if self._first_shown is None or self._first_shown <= 1:
            coverage = "the whole game so far"
        else:
            coverage = (f"turns {self._first_shown} to {turn} in full; read turns 1 to "
                        f"{self._first_shown - 1} with read_record")
        return "\n\n".join([
            f"You are {self.name}.",
            "## Your notebook (private)\n" + files.read_notebook(),
            "## Private messages to you (only you can see these)\n" + files.read_messages(),
            "## The rules as they stood at the start of this turn\n" + game.rules_in_effect(),
            "## Rule changes adopted this turn (when they take effect is for the rules to say)\n"
            + game.adopted_this_turn(),
            "## The state\n" + game.summary(),
            f"## The public record, most recent last ({coverage})\n" + record,
            f"## The request: {request['kind']}, turn {request.get('turn')}\n" + request["text"]
            + (f"\n(Length limit: {request['limit']} characters.)" if request.get("limit") else ""),
        ])

    def respond(self, request: dict, game: ProseGame) -> dict:
        self.game = game
        self._request = request
        self._calls = 0
        kind = request["kind"]
        fallback = {"reply": DEFAULT_REPLIES.get(kind, "(no answer)"), "dispute": ""}
        self.output(f"== {self.name} (AI): {kind}, turn {request.get('turn')} ==")

        def check(answer: ProseAnswer) -> str | None:
            if not answer.reply.strip():
                return "the reply is empty"
            if kind == "message" and answer.reply.strip().lower() != "none" \
                    and parse_message(answer.reply, self.name, game.state["seats"]) is None:
                others = [s for s in game.state["seats"] if s != self.name]
                return f"a message is 'to NAME: text' with NAME one of {', '.join(others)}, or 'none'"
            return None

        try:
            answer = run_request(
                self.client_factory(self.config),
                lambda client: run_structured(client, self.instructions,
                                              self.prompt(request, game), ProseAnswer,
                                              name=self.name, tools=self.tools(),
                                              max_tokens=self.config.max_tokens,
                                              cache=self.config.caching(),
                                              check=check, log=self.log),
                timeout=self.config.time_limit + 120)
        except Exception as e:  # any failure counts as the default answer...
            self.log("failure", error=f"{type(e).__name__}: {e}")
            if is_account_error(e):  # ...except one that stops every seat
                raise ServiceUnavailable(f"{self.name}: {type(e).__name__}: {e}") from e
            self.output(f"   {self.name} failed ({type(e).__name__}); answering {fallback['reply']}")
            return fallback
        if answer is None:
            self.output(f"   {self.name} gives up; answering {fallback['reply']}")
            return fallback
        if files := self.files():
            files.add_note(request.get("turn"), kind, answer.note)
        self.output(f"   {self.name} → {clip(answer.reply.strip(), 300)}")
        return {"reply": answer.reply.strip(), "dispute": answer.dispute.strip()}
