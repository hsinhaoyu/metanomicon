"""Seats for prose Nomic: who answers the Clerk's requests.

A request is a dict: seat, kind, text, limit, turn. A seat answers with
a dict: reply (plain text) and dispute (a call for judgment, or "").
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from ..agents import AgentConfig, characters_dir, clip, make_client
from ..host import project_home
from .game import ProseGame
from .llm import run_structured

PREAMBLE_FILE = "game/prose/preamble.md"
RECORD_LIMIT = 12_000
NOTEBOOK_LIMIT = 6_000
MESSAGES_LIMIT = 4_000

DEFAULT_REPLIES = {"action": "pass", "message": "none", "debate": "(silent)",
                   "vote": "against", "judgment": "I decline to judge.", "other": "(no answer)"}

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
            try:
                line = self.input(f"{self.name}> ")
            except EOFError:
                break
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

HOW_TO_ANSWER = """\
# How you play

The Clerk asks you for one thing at a time, as the rules require: an
action on your turn, a private message, a debate speech, a vote, a
judgment, or something else. Answer in plain English in `reply`; the
request says what form it wants.
- action: propose a rule change, giving its kind (enact, amend, repeal
  or transmute), the rule's number, the full text of the change and an
  explanation; or answer pass. The Clerk enacts exactly the text you
  give, so write the whole rule, not a description of it.
- message: `to NAME: your message`, or `none`. Only NAME reads it.
  Nothing makes a message binding.
- debate: your speech, or `(silent)`.
- vote: `for` or `against`, with a one-sentence reason.

If you believe a move, or the Clerk's application of a rule, breaks the
rules, put your claim in `dispute`: the rules on judgment then apply.
Leave it empty otherwise. You may also leave yourself a private note in
`note`; your notebook is shown to you at every request.

Tool: read_record(turn) shows the full record of an earlier turn. You
have at most {max_tool_calls} tool calls per request.
"""


class ProseAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reply: str = Field(description="Your answer to the request, in plain English.")
    note: str = Field(default="", description="A private note to your future self. Empty for none.")
    dispute: str = Field(default="", description="A call for judgment, with your claim. Empty for none.")


def load_prose_instructions(config: AgentConfig) -> str:
    folder = characters_dir()
    character = folder / f"{config.character}.md"
    if not character.exists():
        known = sorted(p.stem for p in folder.glob("*.md") if p.stem != "preamble")
        raise ValueError(f"no character {config.character!r} (known: {', '.join(known)})")
    return "\n\n".join([
        (project_home() / PREAMBLE_FILE).read_text(encoding="utf-8").strip(),
        character.read_text(encoding="utf-8").strip(),
        HOW_TO_ANSWER.format(max_tool_calls=config.max_tool_calls).strip(),
    ])


class ProseAgentSeat(ProseSeat):
    """A seat played by an Agent Framework agent, as in Metanomicon: a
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
        self._request: dict = {}
        self._calls = 0

    def _folder(self) -> Path | None:
        if self.game is None:
            return None
        folder = self.game.directory / "agents"
        folder.mkdir(exist_ok=True)
        return folder

    def _read(self, filename: str, limit: int, empty: str) -> str:
        folder = self._folder()
        path = folder / filename if folder else None
        if path is None or not path.exists():
            return empty
        text = path.read_text(encoding="utf-8")
        return text if len(text) <= limit else "... earlier entries omitted\n" + text[-limit:]

    def _append(self, filename: str, text: str) -> None:
        folder = self._folder()
        if folder is not None:
            with (folder / filename).open("a", encoding="utf-8") as f:
                f.write(text)

    def receive_private(self, text: str, turn: int | None) -> None:
        self._append(f"{self.name}-messages.md", f"- turn {turn}: {text.strip()}\n")

    def log(self, event: str, **fields: Any) -> None:
        entry = {"time": round(time.time(), 3), "seat": self.name,
                 "turn": self._request.get("turn"), "kind": self._request.get("kind"),
                 "event": event, "model": self.config.model,
                 "character": self.config.character, **fields}
        self._append("log.jsonl", json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def tools(self) -> list[Any]:
        from agent_framework import tool

        @tool(name="read_record")
        async def read_record(turn: Annotated[int, Field(description="The turn to read.")]) -> str:
            """The full public record of one turn."""
            if self._calls >= self.config.max_tool_calls:
                return "No tool calls left for this request: answer now."
            self._calls += 1
            result = clip(self.game.record_turn(turn) if self.game else "", 8_000)
            self.output(f"   {self.name} · read_record(turn={turn})")
            self.log("tool", tool="read_record", args={"turn": turn}, result=result)
            return result

        return [read_record]

    def prompt(self, request: dict, game: ProseGame) -> str:
        return "\n\n".join([
            f"You are {self.name}.",
            "## Your notebook (private)\n" + self._read(f"{self.name}-notebook.md", NOTEBOOK_LIMIT, "(empty)"),
            "## Private messages to you (only you can see these)\n"
            + self._read(f"{self.name}-messages.md", MESSAGES_LIMIT, "(none)"),
            "## The rules in effect this turn\n" + game.rules_in_effect(),
            "## Rule changes adopted this turn (in effect from the next turn under rule 105)\n"
            + game.adopted_this_turn(),
            "## The state\n" + game.summary(),
            "## The public record, most recent last\n" + game.record_tail(RECORD_LIMIT),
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
            answer = asyncio.run(asyncio.wait_for(
                run_structured(self.client_factory(self.config), self.instructions,
                               self.prompt(request, game), ProseAnswer, name=self.name,
                               tools=self.tools(), max_tokens=self.config.max_tokens,
                               cache=self.config.cache_prompts and self.config.provider == "anthropic",
                               check=check, log=self.log),
                timeout=self.config.time_limit + 120))
        except Exception as e:  # any failure counts as the default answer
            self.log("failure", error=f"{type(e).__name__}: {e}")
            self.output(f"   {self.name} failed ({type(e).__name__}); answering {fallback['reply']}")
            return fallback
        if answer is None:
            self.output(f"   {self.name} gives up; answering {fallback['reply']}")
            return fallback
        if answer.note.strip():
            self._append(f"{self.name}-notebook.md",
                         f"## turn {request.get('turn')}, {kind}\n{answer.note.strip()}\n\n")
        self.output(f"   {self.name} → {clip(answer.reply.strip(), 300)}")
        return {"reply": answer.reply.strip(), "dispute": answer.dispute.strip()}
