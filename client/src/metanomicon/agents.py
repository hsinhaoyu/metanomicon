"""AI seats: an Agent Framework agent answers the engine's requests.

Each request gets a fresh agent run. Two things carry over between
requests: the seat's private notebook, notes the agent leaves for its
future self, and the game's public record, which the host keeps. The
agent touches the game only through five tools that call the host's
read-only queries, so any code it runs is evaluated by the game's own
kernel, on a copy of the state, under the game's fuel and memory limits.

Files, in the game's folder:
  agents/NAME-notebook.md   the seat's private notebook
  agents/log.jsonl          every prompt, tool call, result and reply
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, Field, ValidationError

from .host import Host, project_home, scheme_string
from .seats import BILL_TEMPLATE, DEFAULT_REPLIES, Seat

TOOL_OUTPUT_LIMIT = 8_000    # characters of one tool result the agent sees
DIGEST_LIMIT = 12_000        # characters of the public record in each prompt
NOTEBOOK_LIMIT = 6_000       # characters of the notebook in each prompt
MESSAGES_LIMIT = 4_000       # characters of received private messages in each prompt
SIMULATE_STEPS_MAX = 10      # the host allows 50; slow rules make that minutes
DEFAULT_MODEL = "claude-sonnet-5-5"


class Answer(BaseModel):
    """What the agent returns for every request."""

    reply: str = Field(description="Your answer to the request, as Scheme text.")
    note: str = Field(default="", description=(
        "A private note to your future self, added to your notebook. "
        "Empty for none."))


HOW_TO_ANSWER = """\
# How you play

The game engine asks you for one thing at a time: an action on your turn,
a private message when a bill is proposed, a debate speech, or a vote. Answer with Scheme text in `reply`. You may
also leave yourself a private note in `note`; your notebook is shown to
you at every request, and nobody else can read it. Use it for plans,
suspicions and promises you have made.

Replies, by request kind:
- choose-action: `pass`, or `(propose BILL)`, or another action the
  request lists, written `(NAME ARG ...)`.
- message: `(to SEAT "text")` to send one private message to one seat,
  or #f to send none. Only that seat reads the text; the public record
  shows who wrote to whom, never what. The request lists who you may
  write to and the length limit. Nothing makes a message binding.
- debate: your speech as plain text, or #f to stay silent.
- vote: `(yes "one-sentence reason")` or `(no "one-sentence reason")`.

A bill looks like this. It must contain at least one item and change
the game, or it is invalid, ends your turn and scores nothing extra:

""" + BILL_TEMPLATE + """
When a bill takes effect: the vote, the enactment, the scoring and the
win check all happen in the last step of the turn, and that whole step
runs the rules loaded when the step began. So a passed bill's new or
amended rules first run on the next turn: the turn that passes a new
score or winner rule is still scored and judged by the old ones. But the
old rules see the state after enactment, so any rule that reads the
state (variables, scores, or rule source in `rules`) already sees the
bill's changes. Work out a bill's payoff with this in mind, and check it
with simulate_bill, which runs the real steps. (A law could change this
timing; the rules in force decide.)

# The game language

Rules are written in a small Scheme of the game's own, not a standard
one. Use only what is listed here; anything else is an unbound variable.
- Special forms: quote, quasiquote, lambda (with rest arguments), define,
  set! (on variables only), if, begin, let, let*, letrec, named let, cond
  (with =>), case, and, or, when, unless, and define-macro: Lisp-style,
  non-hygienic macros, a procedure from code to code. Not available:
  syntax-rules, do, delay, dynamic-wind, ports, eval. call/cc works, and
  tail calls are proper.
- Data: exact integers and rationals (no floating point; at most 4096
  bits), booleans, symbols, strings, characters, pairs, vectors. All data
  is immutable: there is no set-car!, vector-set! or string-set!, so build
  new values instead.
- Primitives (fixed): the usual list, number, character, string and
  vector procedures (including string-upcase, string-downcase,
  string->list, substring, number->string, list->vector), apply, call/cc,
  error, gensym, string->datum (reads code or data from a string),
  datum->string, display->string. There is no display or printing:
  return a value instead.
- The prelude, an amendable library loaded before the rules: not, map,
  for-each, filter, remove, fold-left, fold-right, reduce, append-map,
  any, every, find, list-index, member, assoc, delete, last, take, drop,
  iota, sort, string-join, alist-ref, alist-set, alist-update, vector-map.
- One namespace: the prelude and every rule share it, and the whole world
  is rebuilt from source at every step. So a rule that reuses a name
  replaces it everywhere: (add-rule not ...) changes every rule that
  calls not, the engine included. A macro added with add-macro rewrites
  the code that uses it; rules load in order, so test with simulate_bill.
- The engine is rules too. engine-step dispatches on the state's phase
  (start, choosing, negotiating, debating, voting), each handled by an
  ordinary rule. The action table maps action names to rules; an action
  is (lambda (state player args) ...) returning (new-state . outbox) and
  must end the turn through finish-turn, as act-pass does. rule-table
  maps rule names to procedures. Only engine-step and accept? start
  protected; a majority can change anything else.
- The state is an association list: turn, seats, phase, next-request,
  prelude, rules (each (name source glossary)), variables (each (name
  value glossary)), protected, actions, pending, debate, crises, seed,
  game-over, winner. Read it with state-ref and var; change it with
  state-set and set-var.
- Limits: every step runs on a budget of fuel and memory (a loop of a
  million iterations runs out). A crash or an exhausted budget rolls the
  turn back as a constitutional crisis; after three in a row the host
  restores the last rules that worked.

Tools: you have at most {max_tool_calls} tool calls for each request, so
spend them well. Every prompt lists the rules with their glossaries; read
the source only of the rules you need, with read_rules. read_state
without a key leaves out the rule and prelude source. Keep calls for
simulate_bill: a bill that has not been simulated often does not do what
its author thinks, in your bills and in others'. Long tool results are cut
short. If the host cannot read your reply you get one chance to fix it;
after that you pass, stay silent or vote no.
"""


@dataclass
class AgentConfig:
    character: str                 # a file in characters/, without .md
    model: str = DEFAULT_MODEL
    provider: str = "anthropic"
    max_tool_calls: int = 12
    time_limit: float = 300.0      # seconds for one request
    max_tokens: int = 8_000
    cache_prompts: bool = True     # Anthropic prompt caching


def characters_dir() -> Path:
    return project_home() / "characters"


def load_instructions(config: AgentConfig) -> str:
    """The system prompt: shared preamble, character, how to answer."""
    folder = characters_dir()
    character = folder / f"{config.character}.md"
    if not character.exists():
        known = sorted(p.stem for p in folder.glob("*.md") if p.stem != "preamble")
        raise ValueError(f"no character {config.character!r} (known: {', '.join(known)})")
    return "\n\n".join([
        (folder / "preamble.md").read_text(encoding="utf-8").strip(),
        character.read_text(encoding="utf-8").strip(),
        HOW_TO_ANSWER.format(max_tool_calls=config.max_tool_calls).strip(),
    ])


def make_client(config: AgentConfig) -> Any:
    """An Agent Framework chat client for the seat's provider."""
    limits = {
        # Our own tool wrappers enforce the budget and tell the agent to
        # answer; these are the framework's backstop.
        "max_function_calls": config.max_tool_calls + 2,
        "max_iterations": config.max_tool_calls + 4,
        "max_duration_seconds": config.time_limit,
        # The host answers one query at a time.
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


def clip(text: str, limit: int = TOOL_OUTPUT_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n;; ... cut: {len(text) - limit} more characters"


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

    def _folder(self) -> Path | None:
        if self.host is None or self.host.directory is None:
            return None
        folder = self.host.directory / "agents"
        folder.mkdir(exist_ok=True)
        return folder

    def notebook_path(self) -> Path | None:
        folder = self._folder()
        return folder / f"{self.name}-notebook.md" if folder else None

    def read_notebook(self) -> str:
        path = self.notebook_path()
        if path is None or not path.exists():
            return "(empty)"
        text = path.read_text(encoding="utf-8")
        if len(text) > NOTEBOOK_LIMIT:
            text = ";; ... earlier notes omitted\n" + text[-NOTEBOOK_LIMIT:]
        return text

    def messages_path(self) -> Path | None:
        folder = self._folder()
        return folder / f"{self.name}-messages.md" if folder else None

    def receive_private(self, text: str, turn: int | None) -> None:
        path = self.messages_path()
        if path is None:
            return
        with path.open("a", encoding="utf-8") as f:
            f.write(f"- turn {turn}: {text.strip()}\n")

    def read_messages(self) -> str:
        path = self.messages_path()
        if path is None or not path.exists():
            return "(none)"
        text = path.read_text(encoding="utf-8")
        if len(text) > MESSAGES_LIMIT:
            text = ";; ... earlier messages omitted\n" + text[-MESSAGES_LIMIT:]
        return text

    def write_note(self, note: str) -> None:
        path = self.notebook_path()
        if path is None or not note.strip():
            return
        with path.open("a", encoding="utf-8") as f:
            f.write(f"## turn {self._request.get('turn')}, {self._request.get('kind')}\n"
                    f"{note.strip()}\n\n")

    def log(self, event: str, **fields: Any) -> None:
        folder = self._folder()
        if folder is None:
            return
        entry = {"time": round(time.time(), 3), "seat": self.name,
                 "turn": self._request.get("turn"), "request": self._request.get("id"),
                 "kind": self._request.get("kind"), "event": event,
                 "model": self.config.model, "character": self.config.character, **fields}
        with (folder / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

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
        scores = _show(host.read_state("variables"))
        return "\n\n".join([
            f"You are {self.name}.",
            "## Your notebook (private)\n" + self.read_notebook(),
            "## Private messages to you (only you can see these)\n" + self.read_messages(),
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
        except Exception as e:  # any failure counts as passing or abstaining
            self.log("failure", error=f"{type(e).__name__}: {e}")
            self.output(f"   {self.name} failed ({type(e).__name__}: {clip(str(e), 200)}); "
                        f"answering {fallback}")
            return fallback
        if answer is None:
            return fallback
        self.write_note(answer.note)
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
                     usage=_usage(response))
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


def _usage(response: Any) -> Any:
    usage = getattr(response, "usage_details", None)
    if usage is None:
        return None
    try:
        return dict(usage)
    except (TypeError, ValueError):
        return str(usage)
