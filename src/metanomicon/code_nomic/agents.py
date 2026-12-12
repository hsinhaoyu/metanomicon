"""Code Nomic's AI seats: an Agent Framework agent answers the engine's requests.

Each request gets a fresh agent run. Two things carry over between
requests: the seat's private notebook, notes the agent leaves for its
future self, and the game's public record, which the host keeps. The
agent touches the game only through five tools that call the host's
read-only queries, so any code it runs is evaluated by the game's own
kernel, on a copy of the state, under the game's fuel and memory limits.

The seat's notebook, received messages and log are kept by
common.memory, in the game's agents/ folder.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, Field, ValidationError

from ..common.llm import AgentConfig, ServiceUnavailable, clip, is_account_error, make_client, usage
from ..common.memory import AgentFiles
from ..common.paths import code_nomic_home
from ..common.prompts import load_instructions as load_prompts
from .host import Host, scheme_string
from .seats import BILL_TEMPLATE, DEFAULT_REPLIES, Seat

DIGEST_LIMIT = 12_000        # characters of the public record in each prompt
SIMULATE_STEPS_MAX = 10      # the host allows 50; slow rules make that minutes


class Answer(BaseModel):
    """What the agent returns for every request."""

    reply: str = Field(description="Your answer to the request, as Scheme text.")
    note: str = Field(default="", description=(
        "A private note to your future self, added to your notebook. "
        "Empty for none."))


def load_instructions(config: AgentConfig) -> str:
    """The system prompt: Code Nomic's guide, then the character."""
    return load_prompts(code_nomic_home() / "prompts", config.character,
                        {"max_tool_calls": str(config.max_tool_calls),
                         "bill_template": BILL_TEMPLATE.strip()})


# -- reading the game for the prompt ----------------------------------------

def record_digest(game_dir: Path | None, limit: int = DIGEST_LIMIT) -> str:
    """The end of the public record, without the notices that repeat it
    (proposals, speeches, votes and results are all recorded directly)."""
    if game_dir is None or not (game_dir / "record.scm").exists():
        return "(no record yet)"
    text = (game_dir / "record.scm").read_text(encoding="utf-8")
    text = "\n".join(line for line in text.splitlines() if not line.startswith(";;"))
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    kept = [b for b in blocks if not (b.startswith("(notice ") and "Turn " not in b)]
    out: list[str] = []
    size = 0
    for block in reversed(kept):
        if size + len(block) > limit:
            out.append(";; ... earlier record omitted")
            break
        out.append(block)
        size += len(block) + 1
    return "\n".join(reversed(out)) or "(no record yet)"


# Uses kernel primitives only, so a law that redefines a prelude helper
# cannot break the index.
_RULES_INDEX_EXPR = """
(let loop ((rs (cdr (assq 'rules state))) (acc '()))
  (if (null? rs)
      (reverse acc)
      (loop (cdr rs) (cons (list (car (car rs)) (car (cdr (cdr (car rs))))) acc))))"""
_INDEX_ENTRY = re.compile(r'\(([^\s()"]+) "((?:[^"\\]|\\.)*)"\)')


def rules_index(host: Host) -> str:
    """One line per rule: its name and glossary entry."""
    result = host.run_scheme(_RULES_INDEX_EXPR)
    if not result.get("ok"):
        return ";; could not list the rules: " + result.get("error", "")
    entries = _INDEX_ENTRY.findall(result.get("value", ""))
    return "\n".join(f"{name}: {gloss.replace(chr(92) + chr(34), chr(34))}"
                     for name, gloss in entries)


def _show(result: dict) -> str:
    if result.get("ok"):
        return result.get("value", "")
    return ";; error: " + result.get("error", "failed")


# -- checking replies --------------------------------------------------------

_STRING = r'"(?:[^"\\]|\\.)*"'
_VOTE = re.compile(rf"(?:yes|no|\(\s*(?:yes|no)(?:\s+{_STRING})?\s*\))", re.S)
_SPEECH = re.compile(rf"(?:#f|{_STRING})", re.S)
_MESSAGE = re.compile(rf"(?:#f|\(\s*to\s+([^\s()\"]+)\s+{_STRING}\s*\))", re.S)
_LOOSE_MESSAGE = re.compile(r"\(\s*to\s+([^\s()\"]+)\s+(.*)\)", re.S)


def as_speech(reply: str) -> str:
    """A debate reply as the host wants it: a Scheme string or #f. Plain
    text is quoted, since models often forget to."""
    reply = reply.strip()
    if _SPEECH.fullmatch(reply):
        return reply
    return scheme_string(reply)


def as_message(reply: str) -> str:
    """A message reply as the host wants it: (to SEAT "text") or #f. An
    unquoted text, as in (to bob let's deal), is quoted."""
    reply = reply.strip()
    if _MESSAGE.fullmatch(reply):
        return reply
    loose = _LOOSE_MESSAGE.fullmatch(reply)
    if loose and not loose.group(2).lstrip().startswith('"'):
        return f"(to {loose.group(1)} {scheme_string(loose.group(2).strip())})"
    return reply


def listed_recipients(body: str) -> list[str] | None:
    found = re.findall(r"\(to \(([^()]*)\)\)", body)
    return found[-1].split() if found else None


def listed_actions(body: str) -> list[str] | None:
    match = re.search(r"\(actions \(([^()]*)\)\)", body)
    return match.group(1).split() if match else None


def reply_problem(reply: str, kind: str, body: str, host: Host) -> str | None:
    """Why the host could not use this reply, or None if it is fine."""
    reply = reply.strip()
    if not reply:
        return "the reply is empty"
    # one datum, readable by the game's own reader
    count = host.run_scheme(f"(length (quote ({reply})))")
    if not count.get("ok"):
        return "the game cannot read it: " + count.get("error", "")
    if count.get("value") != "1":
        return "the reply must be exactly one Scheme datum"
    if kind == "vote" and not _VOTE.fullmatch(reply):
        return 'a vote is (yes "reason") or (no "reason")'
    if kind == "message":
        match = _MESSAGE.fullmatch(reply)
        if not match:
            return 'a message is (to SEAT "text"), or #f to send none'
        recipients = listed_recipients(body)
        if match.group(1) and recipients and match.group(1) not in recipients:
            return f"{match.group(1)} is not a seat you can write to: {' '.join(recipients)}"
    if kind == "debate" and not _SPEECH.fullmatch(reply):
        return 'a speech is one Scheme string, like "...", or #f for silence'
    if kind == "choose-action":
        actions = listed_actions(body)
        head = re.match(r"\(?\s*([^\s()]+)", reply)
        if actions and head and head.group(1) not in actions:
            return f"{head.group(1)} is not one of the actions offered: {' '.join(actions)}"
    return None


# -- the seat ----------------------------------------------------------------

class AgentSeat(Seat):
    """A seat played by an Agent Framework agent."""

    def __init__(self, name: str, config: AgentConfig,
                 client_factory: Callable[[AgentConfig], Any] = make_client,
                 output: Callable[[str], None] = print) -> None:
        self.name = name
        self.config = config
        self.instructions = load_instructions(config)
        self.client_factory = client_factory
        self.output = output
        # per request
        self.host: Host | None = None
        self._calls = 0
        self._started = 0.0
        self._request: dict = {}

    # files

    def files(self) -> AgentFiles | None:
        if self.host is None or self.host.directory is None:
            return None
        return AgentFiles(self.host.directory, self.name)

    def receive_private(self, text: str, turn: int | None) -> None:
        if files := self.files():
            files.add_message(turn, text)

    def log(self, event: str, **fields: Any) -> None:
        if files := self.files():
            files.log(turn=self._request.get("turn"), request=self._request.get("id"),
                      kind=self._request.get("kind"), event=event, model=self.config.model,
                      character=self.config.character, **fields)

    # tools

    def _tool(self, name: str, args: dict, run: Callable[[], str]) -> str:
        if self._calls >= self.config.max_tool_calls:
            text = ";; tool budget used up: give your answer now"
        elif time.monotonic() - self._started > self.config.time_limit:
            text = ";; time is up: give your answer now"
        else:
            self._calls += 1
            shown = ", ".join(f"{k}={v!r}" for k, v in args.items() if v not in (None, ""))
            self.output(f"   {self.name} · {name}({clip(shown, 60)})")
            text = clip(run())
        self.log("tool", tool=name, args=args, result=text)
        return text

    def tools(self) -> list[Any]:
        from agent_framework import tool

        seat = self

        def host() -> Host:
            assert seat.host is not None
            return seat.host

        # Tools are async so they run on the event loop's thread, one at a
        # time, instead of in worker threads: the host is not thread-safe.

        @tool(name="read_rules")
        async def read_rules(
            name: Annotated[str | None, Field(description=(
                "A rule's name; omit for the list of rules and glossaries."))] = None,
        ) -> str:
            """Source and glossary entry of one rule."""
            if not name:
                return seat._tool("read_rules", {}, lambda: rules_index(host()))
            return seat._tool("read_rules", {"name": name}, lambda: _show(host().read_rules(name)))

        @tool(name="read_state")
        async def read_state(
            key: Annotated[str | None, Field(description=(
                "One field of the state, such as variables, phase, pending or "
                "actions; omit for the whole state without rule and prelude source."))] = None,
        ) -> str:
            """The current game state, or one field of it."""
            return seat._tool("read_state", {"key": key},
                              lambda: _show(host().read_state(key, brief=not key)))

        @tool(name="read_past_state")
        async def read_past_state(
            step: Annotated[int, Field(description="The engine step number.")],
            key: Annotated[str | None, Field(description="One field; omit for all but source.")] = None,
        ) -> str:
            """The saved state after an earlier engine step."""
            return seat._tool("read_past_state", {"step": step, "key": key},
                              lambda: _show(host().read_past_state(step, key, brief=not key)))

        @tool(name="run_scheme")
        async def run_scheme(
            expr: Annotated[str, Field(description="Scheme forms; `state` is bound to a copy of the state.")],
        ) -> str:
            """Evaluate Scheme in the game's world, on a copy. Nothing touches the real game."""
            return seat._tool("run_scheme", {"expr": expr}, lambda: _show(host().run_scheme(expr)))

        @tool(name="simulate_bill")
        async def simulate_bill(
            bill: Annotated[str, Field(description="A (bill ...) form.")],
            answers: Annotated[str, Field(description=(
                "Hypothetical answers, a list of (SEAT KIND ANSWER), SEAT may be *; "
                "for example ((* vote yes) (bob choose-action pass)). Unanswered "
                "requests get pass, #f or no."))] = "()",
            steps: Annotated[int, Field(description=f"Engine steps to run, at most {SIMULATE_STEPS_MAX}.")] = 6,
        ) -> str:
            """Enact the bill on a copy as if it had passed, then run some engine steps.

            Returns the final state, with the names of rules added, amended or
            repealed in place of the rule source, and the messages of each step."""
            def run() -> str:
                r = host().simulate(bill, seat=seat.name, answers=answers,
                                    steps=max(1, min(steps, SIMULATE_STEPS_MAX)), brief=True)
                if r.get("ok"):
                    return r.get("state", "") + "\n;; log\n" + r.get("log", "")
                return ";; " + r.get("error", "simulation failed") + "\n;; log\n" + r.get("log", "")
            return seat._tool("simulate_bill", {"bill": bill, "answers": answers, "steps": steps}, run)

        return [read_rules, read_state, read_past_state, run_scheme, simulate_bill]

    # answering

    def prompt(self, request: dict, host: Host) -> str:
        files = AgentFiles(host.directory, self.name) if host.directory else None
        scores = _show(host.read_state("variables"))
        return "\n\n".join([
            f"You are {self.name}.",
            "## Your notebook (private)\n" + (files.read_notebook() if files else "(empty)"),
            "## Private messages to you (only you can see these)\n"
            + (files.read_messages() if files else "(none)"),
            "## The public record so far\n" + record_digest(host.directory),
            "## Variables now (including scores)\n" + clip(scores, 3000),
            "## The rules now (name: glossary; read the source with read_rules)\n"
            + clip(rules_index(host), 12_000),
            f"## The request: {request['kind']}, turn {request.get('turn')}\n"
            + request.get("body", ""),
        ])

    def respond(self, request: dict, host: Host) -> str:
        self.host = host
        self._request = request
        self._calls = 0
        self._started = time.monotonic()
        kind = request["kind"]
        fallback = DEFAULT_REPLIES.get(kind, "#f")
        self.output(f"== {self.name} (AI): {kind}, turn {request.get('turn')} ==")
        try:
            answer = asyncio.run(asyncio.wait_for(
                self._answer(request, host), timeout=self.config.time_limit + 120))
        except Exception as e:  # any failure counts as passing or abstaining...
            self.log("failure", error=f"{type(e).__name__}: {e}")
            if is_account_error(e):  # ...except one that stops every seat
                raise ServiceUnavailable(f"{self.name}: {type(e).__name__}: {e}") from e
            self.output(f"   {self.name} failed ({type(e).__name__}: {clip(str(e), 200)}); "
                        f"answering {fallback}")
            return fallback
        if answer is None:
            return fallback
        if files := self.files():
            files.add_note(request.get("turn"), kind, answer.note)
        return answer.reply.strip()

    async def _answer(self, request: dict, host: Host) -> Answer | None:
        from agent_framework import Agent

        caching = self.config.cache_prompts and self.config.provider == "anthropic"
        # With caching, the system prompt is one block marked for caching:
        # it is the same for every request, so later requests reuse it. The
        # top-level cache_control also caches each request's conversation
        # as it grows, so each model call in the tool loop reuses the last.
        instructions: Any = ([{"type": "text", "text": self.instructions,
                               "cache_control": {"type": "ephemeral"}}]
                             if caching else self.instructions)
        agent = Agent(self.client_factory(self.config), instructions,
                      name=self.name, tools=self.tools())
        session = agent.create_session()
        options: dict[str, Any] = {"response_format": Answer,
                                   "max_tokens": self.config.max_tokens}
        if caching:
            options["cache_control"] = {"type": "ephemeral"}
        message = self.prompt(request, host)
        self.log("prompt", instructions=self.instructions, prompt=message)
        for attempt in (1, 2):
            response = await agent.run(message, session=session, options=options)
            answer, problem = self._read_answer(response)
            if answer is not None and request["kind"] == "debate":
                answer.reply = as_speech(answer.reply)
            if answer is not None and request["kind"] == "message":
                answer.reply = as_message(answer.reply)
            if answer is not None:
                problem = reply_problem(answer.reply, request["kind"], request.get("body", ""), host)
            self.log("reply", attempt=attempt, text=response.text, problem=problem,
                     usage=usage(response))
            if problem is None and answer is not None:
                self.output(f"   {self.name} → {clip(answer.reply.strip(), 300)}")
                return answer
            self.output(f"   {self.name}'s reply was unusable: {problem}")
            message = (f"Your reply could not be used: {problem}. "
                       "Answer the same request again.")
        self.output(f"   {self.name} gives up; answering {DEFAULT_REPLIES.get(request['kind'], '#f')}")
        return None

    @staticmethod
    def _read_answer(response: Any) -> tuple[Answer | None, str | None]:
        try:
            value = response.value
        except (ValidationError, ValueError) as e:
            value = None
            error = str(e)
        else:
            error = "no answer"
        if isinstance(value, Answer):
            return value, None
        # some providers return the JSON as plain text, perhaps fenced
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (response.text or "").strip())
        try:
            return Answer.model_validate_json(text), None
        except ValidationError:
            return None, ('answer with a JSON object {"reply": "...", "note": "..."}; '
                          + clip(error, 300))

