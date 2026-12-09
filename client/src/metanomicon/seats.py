"""Seats: who answers the engine's requests.

A seat turns a request from the host into a reply in Scheme text.
Phase 2 has humans at the terminal and scripted seats; Phase 3 adds AI
agents as a third kind.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import tempfile
from collections.abc import Callable, Iterable

from .host import Host, scheme_string

# What a seat says when it has nothing better to say.
DEFAULT_REPLIES = {"choose-action": "pass", "message": "#f", "debate": "#f", "vote": "no"}


class Seat:
    name: str

    def respond(self, request: dict, host: Host) -> str:
        raise NotImplementedError

    def receive_private(self, text: str, turn: int | None) -> None:
        """A private notification for this seat alone (e.g. a message from
        another seat). Seats that remember things override this."""


class ScriptedSeat(Seat):
    """Answers from a script.

    script maps a request kind to either a list of replies, used in
    order and then falling back to the default, or a function
    (request) -> reply. Replies are Scheme text.
    """

    def __init__(self, name: str,
                 script: dict[str, Iterable[str] | Callable[[dict], str]] | None = None) -> None:
        self.name = name
        self._functions: dict[str, Callable[[dict], str]] = {}
        self._queues: dict[str, list[str]] = {}
        for kind, answers in (script or {}).items():
            if callable(answers):
                self._functions[kind] = answers
            else:
                self._queues[kind] = list(answers)

    def respond(self, request: dict, host: Host) -> str:
        kind = request["kind"]
        if kind in self._functions:
            return self._functions[kind](request)
        queue = self._queues.get(kind)
        if queue:
            return queue.pop(0)
        return DEFAULT_REPLIES.get(kind, "#f")


BILL_TEMPLATE = """\
(bill
  (explanation "What the bill does and why others should support it.")

  ;; Items, each with an English explanation:
  ;;   (define-variable name value "why")         value is literal data
  ;;   (add-rule name (lambda ...) "why")
  ;;   (amend-rule name (lambda ...) "why")
  ;;   (add-macro name (lambda (form ...) ...) "why")
  ;;   (repeal-rule name "why")
  ;;   (add-action name (lambda (state player args) ...) "why")
  ;;   (remove-action name "why")
  ;;   (protect name ...)  (unprotect name ...)
  )
"""

HELP = """\
Inspect (any time):
  rules [name]       read the rules and their glossary
  state [key]        read the state, or one field of it
  past N             read the state after step N
  eval EXPR          run Scheme against a copy of the game (state is bound)
  bill               write or edit your draft bill in $EDITOR
  show               show your draft bill
  sim [STEPS]        simulate your draft bill
Answer:
  pass | propose     (choose-action) pass, or propose your draft bill
  to SEAT TEXT | skip   (message) send one private message, or none
  say TEXT | skip    (debate) give a speech, or stay silent
  yes [REASON] | no [REASON]   (vote)
  raw SCHEME         send any reply, e.g. raw (bribe)"""


class HumanSeat(Seat):
    """A person at the terminal. Several human seats share one terminal."""

    def __init__(self, name: str, input_fn: Callable[[str], str] = input,
                 output_fn: Callable[[str], None] = print) -> None:
        self.name = name
        self.input = input_fn
        self.output = output_fn
        self.draft: str | None = None

    def respond(self, request: dict, host: Host) -> str:
        kind = request["kind"]
        self.output("")
        self.output(f"== {self.name}: {kind} (turn {request.get('turn')}) ==")
        self.output(request.get("body", ""))
        self.output("(type help for commands)")
        while True:
            try:
                line = self.input(f"{self.name}> ").strip()
            except EOFError:
                return DEFAULT_REPLIES.get(kind, "#f")
            if not line:
                continue
            command, _, rest = line.partition(" ")
            rest = rest.strip()
            answer = self._command(command, rest, kind, host)
            if answer is not None:
                return answer

    def _command(self, command: str, rest: str, kind: str, host: Host) -> str | None:
        if command == "help":
            self.output(HELP)
        elif command == "rules":
            self._show(host.read_rules(rest or None))
        elif command == "state":
            self._show(host.read_state(rest or None))
        elif command == "past":
            if rest.isdigit():
                self._show(host.read_past_state(int(rest)))
            else:
                self.output("usage: past N")
        elif command == "eval":
            self._show(host.run_scheme(rest))
        elif command == "bill":
            self.draft = edit_text(self.draft or BILL_TEMPLATE)
            self.output(self.draft)
        elif command == "show":
            self.output(self.draft or "(no draft; type bill)")
        elif command == "sim":
            if not self.draft:
                self.output("(no draft; type bill)")
            else:
                result = host.simulate(self.draft, seat=self.name,
                                       steps=int(rest) if rest.isdigit() else 6)
                if result.get("ok"):
                    self.output(result.get("state", ""))
                    self.output(";; log")
                    self.output(result.get("log", ""))
                else:
                    self.output(";; " + result.get("error", "simulation failed"))
        elif command == "pass" and kind == "choose-action":
            return "pass"
        elif command == "propose" and kind == "choose-action":
            if not self.draft:
                self.output("(no draft; type bill first)")
            else:
                return f"(propose {self.draft})"
        elif command == "to" and kind == "message":
            seat, _, text = rest.partition(" ")
            if not seat or not text.strip():
                self.output("usage: to SEAT TEXT")
            else:
                return f"(to {seat} {scheme_string(text.strip())})"
        elif command == "skip" and kind == "message":
            return "#f"
        elif command == "say" and kind == "debate":
            return scheme_string(rest)
        elif command == "skip" and kind == "debate":
            return "#f"
        elif command in ("yes", "no") and kind == "vote":
            return f"({command} {scheme_string(rest)})" if rest else command
        elif command == "raw" and rest:
            return rest
        else:
            self.output(f"not a command here: {command} (type help)")
        return None

    def _show(self, result: dict) -> None:
        if result.get("ok"):
            self.output(result.get("value", ""))
        else:
            self.output(";; " + result.get("error", "failed"))


def edit_text(initial: str) -> str:
    """Opens $EDITOR on the text and returns what was saved."""
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vi"
    with tempfile.NamedTemporaryFile("w+", suffix=".scm", delete=False) as f:
        f.write(initial)
        path = f.name
    try:
        subprocess.run([*shlex.split(editor), path], check=False)
        with open(path, encoding="utf-8") as f:
            return f.read()
    finally:
        os.unlink(path)
