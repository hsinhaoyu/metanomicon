"""Talking to the Scheme host over JSON Lines.

The host is started as a subprocess. It sends requests, notifications,
records, crises and results on its standard output, one JSON object per
line, and reads replies and queries on its standard input.
"""

from __future__ import annotations

import collections
import itertools
import json
import os
import subprocess
from pathlib import Path


def project_home() -> Path:
    """The repository root, where src/, bin/, prelude/ and game/ live."""
    env = os.environ.get("METANOMICON_HOME")
    if env:
        return Path(env).resolve()
    # client/src/metanomicon/host.py -> repository root
    return Path(__file__).resolve().parents[3]


class HostError(RuntimeError):
    pass


class Host:
    """A running host process."""

    def __init__(self, args: list[str], home: Path | None = None,
                 directory: Path | None = None) -> None:
        self.home = home or project_home()
        # the game's folder, where the host keeps its record and steps
        self.directory = directory
        env = dict(os.environ, METANOMICON_HOME=str(self.home))
        self.process = subprocess.Popen(
            ["chibi-scheme", "-I", "src", "bin/host.scm", *args],
            cwd=self.home,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._buffer: collections.deque[dict] = collections.deque()
        self._ids = itertools.count(1)

    @classmethod
    def new_game(cls, directory: str | Path, seats: list[str], *, seed: int | None = None,
                 max_turns: int | None = None, fuel: int | None = None,
                 memory: int | None = None, message_length: int | None = None,
                 home: Path | None = None) -> Host:
        # the host runs in the repository root, so pass an absolute path
        args = ["new", str(Path(directory).resolve()), *seats]
        for flag, value in (("--seed", seed), ("--max-turns", max_turns),
                            ("--fuel", fuel), ("--memory", memory),
                            ("--message-length", message_length)):
            if value is not None:
                args += [flag, str(value)]
        return cls(args, home, Path(directory).resolve())

    @classmethod
    def resume_game(cls, directory: str | Path, home: Path | None = None) -> Host:
        return cls(["resume", str(Path(directory).resolve())], home, Path(directory).resolve())

    # -- low level ------------------------------------------------------

    def send(self, message: dict) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def _receive(self) -> dict | None:
        assert self.process.stdout is not None
        while True:
            line = self.process.stdout.readline()
            if not line:
                return None
            line = line.strip()
            if line:
                return json.loads(line)

    def next_message(self) -> dict | None:
        """The next message from the host, or None when it has exited."""
        if self._buffer:
            return self._buffer.popleft()
        return self._receive()

    # -- replies and queries ---------------------------------------------

    def reply(self, request_id: int, value: str) -> None:
        """Answers a request. value is Scheme text."""
        self.send({"type": "reply", "id": request_id, "value": value})

    def query(self, kind: str, **fields) -> dict:
        """Sends a query and waits for its result. Other messages that
        arrive meanwhile are kept for next_message."""
        qid = f"q{next(self._ids)}"
        self.send({"type": kind, "id": qid, **fields})
        while True:
            message = self._receive()
            if message is None:
                raise HostError("the host exited while answering a query")
            if message.get("type") == "result" and message.get("id") == qid:
                return message
            if message.get("type") == "error" and message.get("id") in (None, qid):
                # the host could not read the query: waiting longer would hang
                raise HostError(f"the host could not answer the query: {message.get('message')}")
            self._buffer.append(message)

    def read_state(self, key: str | None = None, *, brief: bool = False) -> dict:
        """The state, or one field of it. brief leaves out the prelude and
        rule source, which are most of the state's size."""
        return self.query("read_state", **_view(key, brief))

    def read_rules(self, name: str | None = None) -> dict:
        return self.query("read_rules", **({"name": name} if name else {}))

    def read_past_state(self, step: int, key: str | None = None, *, brief: bool = False) -> dict:
        return self.query("read_past_state", step=step, **_view(key, brief))

    def run_scheme(self, expr: str) -> dict:
        return self.query("run_scheme", expr=expr)

    def simulate(self, bill: str, *, seat: str | None = None, answers: str = "()",
                 steps: int = 6, brief: bool = False) -> dict:
        """brief shows the final state without prelude, and with only the
        names of rules the simulation added, amended or repealed."""
        fields = {"bill": bill, "answers": answers, "steps": steps}
        if brief:
            fields["brief"] = True
        if seat:
            fields["seat"] = seat
        return self.query("simulate", **fields)

    def close(self) -> None:
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()


def _view(key: str | None, brief: bool) -> dict:
    fields: dict = {}
    if key:
        fields["key"] = key
    if brief:
        fields["brief"] = True
    return fields


def scheme_string(text: str) -> str:
    """A Python string as a Scheme string literal."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
