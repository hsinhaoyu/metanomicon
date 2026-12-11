"""An agent seat's files in the game's folder, under agents/.

  agents/NAME-notebook.md   notes the agent leaves for its future self
  agents/NAME-messages.md   private messages it has received
  agents/log.jsonl          every prompt, tool call, result and reply
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

NOTEBOOK_LIMIT = 6_000       # characters of the notebook in each prompt
MESSAGES_LIMIT = 4_000       # characters of received private messages in each prompt


class AgentFiles:
    def __init__(self, game_dir: Path, seat: str) -> None:
        self.folder = game_dir / "agents"   # made on the first write
        self.seat = seat
        self.notebook = self.folder / f"{seat}-notebook.md"
        self.messages = self.folder / f"{seat}-messages.md"

    def read_notebook(self) -> str:
        return _tail(self.notebook, NOTEBOOK_LIMIT, "(empty)", "earlier notes omitted")

    def add_note(self, turn: Any, kind: Any, note: str) -> None:
        if note.strip():
            _append(self.notebook, f"## turn {turn}, {kind}\n{note.strip()}\n\n")

    def read_messages(self) -> str:
        return _tail(self.messages, MESSAGES_LIMIT, "(none)", "earlier messages omitted")

    def add_message(self, turn: Any, text: str) -> None:
        _append(self.messages, f"- turn {turn}: {text.strip()}\n")

    def log(self, **entry: Any) -> None:
        entry = {"time": round(time.time(), 3), "seat": self.seat, **entry}
        _append(self.folder / "log.jsonl", json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def _tail(path: Path, limit: int, empty: str, cut: str) -> str:
    if not path.exists():
        return empty
    text = path.read_text(encoding="utf-8")
    return text if len(text) <= limit else f";; ... {cut}\n" + text[-limit:]


def _append(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(text)
