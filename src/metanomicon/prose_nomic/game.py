"""The state of a Prose Nomic game, and the folder that keeps it.

The rules are numbered paragraphs of English. Nothing here interprets
them: the Clerk (a model) reads them and returns steps, and this module
only checks that a step is well formed and applies it.

A game is a folder:
  state.json            the current state
  steps/NNNNNN.json     every step: the Clerk's step, the replies, the state after
  record.md             the public record
  private/SEAT.md       private messages to one seat
  clerk/log.jsonl       the Clerk's prompts, steps and usage
  agents/               agent seats' notebooks, messages and log
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..common.paths import prose_nomic_home

RULES_FILE = "initial-rules.md"


def initial_rules(path: Path | None = None) -> list[dict]:
    """Reads the numbered rules from the rules file. Rules from 201 on
    start mutable (rule 111)."""
    text = (path or prose_nomic_home() / RULES_FILE).read_text(encoding="utf-8")
    rules: list[dict] = []
    for block in re.split(r"\n\s*\n", text):
        match = re.match(r"\s*(\d+)\.\s+(.*)", block, re.S)
        if match:
            number = int(match.group(1))
            body = " ".join(match.group(2).split())
            rules.append({"number": number, "text": body, "mutable": number >= 201})
    if not rules:
        raise ValueError(f"no numbered rules in {path or RULES_FILE}")
    return rules


_HEADING = re.compile(r"^\s*#+\s*Turn\s+\d+\s*$", re.I)

TARGET_RULE = 207
_TARGET = re.compile(r"reaches (\d+) points or more")


def with_target(rules: list[dict], target: int) -> list[dict]:
    """The rules with a different winning score in rule 207, for a shorter
    game. The rules file itself is not changed."""
    out = []
    for rule in rules:
        if rule["number"] == TARGET_RULE:
            text, count = _TARGET.subn(f"reaches {target} points or more", rule["text"])
            if count != 1:
                raise ValueError(f"rule {TARGET_RULE} does not name a target score")
            rule = {**rule, "text": text}
        out.append(rule)
    return out


def rules_text(rules: list[dict]) -> str:
    return "\n\n".join(f"{r['number']}. ({'mutable' if r['mutable'] else 'immutable'}) {r['text']}"
                       for r in sorted(rules, key=lambda r: r["number"]))


@dataclass
class ProseGame:
    directory: Path
    state: dict
    step_number: int = 0
    _record_turn: int | None = field(default=None, repr=False)

    # -- creating and loading ------------------------------------------------

    @classmethod
    def new(cls, directory: str | Path, seats: list[str], max_turns: int | None = None,
            rules: list[dict] | None = None) -> "ProseGame":
        directory = Path(directory).resolve()
        if (directory / "state.json").exists():
            raise SystemExit(f"{directory} already holds a game; use resume")
        if len(seats) < 2 or len(set(seats)) != len(seats):
            raise SystemExit("a game needs at least two seats with different names")
        rules = rules if rules is not None else initial_rules()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "steps").mkdir(exist_ok=True)
        state = {
            "turn": 1,
            "max_turns": max_turns,
            "seats": seats,
            "current_player": None,
            "phase": f"the game begins: turn 1, the first seat is {seats[0]}",
            "rules": rules,
            "rules_at_turn_start": rules,
            "adopted_this_turn": [],
            "scores": {s: 0 for s in seats},
            "ledger": {},
            "pending": "",
            "outstanding": [],
            "game_over": False,
            "winners": [],
            "end_reason": None,
        }
        game = cls(directory, state)
        game.record(f"The game begins. Seats, in order: {', '.join(seats)}.")
        game.save()
        return game

    @classmethod
    def load(cls, directory: str | Path) -> "ProseGame":
        directory = Path(directory).resolve()
        path = directory / "state.json"
        if not path.exists():
            raise SystemExit(f"no prose game in {directory}")
        state = json.loads(path.read_text(encoding="utf-8"))
        if "winner" in state:  # games saved before shared wins
            winner = state.pop("winner")
            state.setdefault("winners", [winner] if winner else [])
        steps = sorted((directory / "steps").glob("*.json"))
        game = cls(directory, state, step_number=int(steps[-1].stem) if steps else 0)
        game._record_turn = state["turn"]
        return game

    def save(self) -> None:
        (self.directory / "state.json").write_text(
            json.dumps(self.state, indent=1, ensure_ascii=False), encoding="utf-8")

    def save_step(self, step: dict, replies: list[dict]) -> None:
        self.step_number += 1
        path = self.directory / "steps" / f"{self.step_number:06d}.json"
        path.write_text(json.dumps({"step": step, "replies": replies, "state": self.state},
                                   indent=1, ensure_ascii=False), encoding="utf-8")
        self.save()

    # -- record and private messages ---------------------------------------

    def record(self, text: str) -> None:
        # Turn headings are the program's: a Clerk entry that writes one
        # (as it did in prose4) would split the turn in two for read_record.
        text = "\n".join(line for line in text.strip().splitlines()
                         if not _HEADING.match(line)).strip()
        if not text:
            return
        with (self.directory / "record.md").open("a", encoding="utf-8") as f:
            if self._record_turn != self.state["turn"]:
                self._record_turn = self.state["turn"]
                f.write(f"\n## Turn {self.state['turn']}\n\n")
            f.write(text + "\n\n")

    def record_text(self) -> str:
        path = self.directory / "record.md"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def record_turns(self) -> list[tuple[int, str]]:
        """The record as (turn, text) pairs, in order."""
        parts = re.split(r"^## Turn (\d+)[ \t]*\n", self.record_text(), flags=re.M)
        turns: dict[int, str] = {}
        for number, body in zip(parts[1::2], parts[2::2]):
            # a turn split by a stray heading is joined again
            turns[int(number)] = (turns.get(int(number), "") + "\n\n" + body).strip()
        return list(turns.items())

    def record_turn(self, turn: int) -> str:
        text = dict(self.record_turns()).get(turn, "")
        return text or f"(nothing recorded for turn {turn})"

    def recent_record(self, limit: int) -> tuple[str, int | None]:
        """The latest whole turns of the record that fit in limit characters
        (the current turn always, cut at its start if it alone is too long),
        and the first turn shown."""
        shown: list[tuple[int, str]] = []
        size = 0
        for number, body in reversed(self.record_turns()):
            block = f"## Turn {number}\n\n{body}"
            if shown and size + len(block) > limit:
                break
            shown.insert(0, (number, block))
            size += len(block) + 2
        if not shown:
            return "(no record yet)", None
        text = "\n\n".join(block for _, block in shown)
        if len(text) > limit:
            # not even the current turn is whole: it stays readable with read_record
            return "... the start of this turn is omitted\n" + text[-limit:], shown[0][0] + 1
        return text, shown[0][0]

    def record_tail(self, limit: int) -> str:
        text = self.record_text().strip()
        if len(text) <= limit:
            return text or "(no record yet)"
        return "... earlier record omitted\n" + text[-limit:]

    def private(self, seat: str, text: str) -> None:
        folder = self.directory / "private"
        folder.mkdir(exist_ok=True)
        with (folder / f"{seat}.md").open("a", encoding="utf-8") as f:
            f.write(f"- turn {self.state['turn']}: {text.strip()}\n")

    # -- views ---------------------------------------------------------------

    def rules_in_effect(self) -> str:
        return rules_text(self.state["rules_at_turn_start"])

    def adopted_this_turn(self) -> str:
        changes = self.state["adopted_this_turn"]
        return "\n".join(f"- {c}" for c in changes) if changes else "(none)"

    def summary(self) -> str:
        s = self.state
        ledger = "\n".join(f"- {k}: {v}" for k, v in s["ledger"].items()) or "(empty)"
        return "\n".join([
            f"Turn: {s['turn']}" + (f" of at most {s['max_turns']}" if s["max_turns"] else ""),
            f"Seats, in order: {', '.join(s['seats'])}",
            f"Current player: {s['current_player'] or '(not yet named)'}",
            f"Scores: {', '.join(f'{k} {v}' for k, v in s['scores'].items())}",
            f"Proposal on the table: {s['pending'] or '(none)'}",
            f"Ledger:\n{ledger}",
        ])

    # -- applying the Clerk's steps -------------------------------------------

    def problems(self, step: Any) -> list[str]:
        """What in a step cannot be carried out. A step with problems goes
        back to the Clerk once."""
        seats = self.state["seats"]
        numbers = {r["number"] for r in self.state["rules"]}
        found: list[str] = []
        for r in step.requests:
            if r.seat not in seats:
                found.append(f"request to {r.seat!r}, who is not a seat ({', '.join(seats)})")
            if not r.text.strip():
                found.append(f"request to {r.seat} has no text")
        for s in step.scores:
            if s.seat not in seats:
                found.append(f"score for {s.seat!r}, who is not a seat")
        for c in step.rule_changes:
            if c.kind in ("amend", "repeal", "transmute") and c.number not in numbers:
                found.append(f"{c.kind} of rule {c.number}, which does not exist")
            if c.kind == "enact" and c.number in numbers:
                found.append(f"enact of rule {c.number}, which already exists (use 0 for the next number)")
            if c.kind in ("enact", "amend") and not c.text.strip():
                found.append(f"{c.kind} of rule {c.number} without its full text")
            if c.kind == "transmute" and c.mutable is None:
                found.append(f"transmute of rule {c.number} without the result (mutable true or false)")
        if step.current_player is not None and step.current_player not in seats:
            found.append(f"current player {step.current_player!r} is not a seat")
        for w in step.winners if step.game_over else []:
            if w not in seats:
                found.append(f"winner {w!r} is not a seat")
        return found

    def apply(self, step: Any) -> list[str]:
        """Applies a step, skipping any part that cannot be carried out.
        Returns what was skipped."""
        skipped = self.problems(step)
        s = self.state
        for entry in step.record:
            if entry.strip():
                self.record(entry)
        for sc in step.scores:
            if sc.seat in s["scores"]:
                s["scores"][sc.seat] = sc.points
        rules = {r["number"]: dict(r) for r in s["rules"]}
        for c in step.rule_changes:
            if c.kind == "enact" and c.number not in rules and c.text.strip():
                number = c.number or (max(rules) + 1 if rules else 1)
                rules[number] = {"number": number, "text": c.text.strip(),
                                 "mutable": True if c.mutable is None else c.mutable}
                s["adopted_this_turn"].append(f"enacted rule {number}")
            elif c.kind == "amend" and c.number in rules and c.text.strip():
                rules[c.number]["text"] = c.text.strip()
                s["adopted_this_turn"].append(f"amended rule {c.number}: {c.text.strip()}")
            elif c.kind == "repeal" and c.number in rules:
                del rules[c.number]
                s["adopted_this_turn"].append(f"repealed rule {c.number}")
            elif c.kind == "transmute" and c.number in rules and c.mutable is not None:
                rules[c.number]["mutable"] = c.mutable
                s["adopted_this_turn"].append(
                    f"transmuted rule {c.number}: now {'mutable' if c.mutable else 'immutable'}")
        s["rules"] = sorted(rules.values(), key=lambda r: r["number"])
        for item in step.ledger:
            if item.value == "":
                s["ledger"].pop(item.key, None)
            else:
                s["ledger"][item.key] = item.value
        s["phase"] = step.phase or s["phase"]
        if step.pending is not None:
            s["pending"] = step.pending
        if step.current_player is not None and step.current_player in s["seats"]:
            s["current_player"] = step.current_player
        if step.game_over:
            s["game_over"] = True
            s["winners"] = [w for w in dict.fromkeys(step.winners) if w in s["seats"]]
            s["end_reason"] = "won" if s["winners"] else "ended"
        elif step.turn_ends:
            self.end_turn()
        return skipped

    def end_turn(self) -> None:
        s = self.state
        s["turn"] += 1
        s["rules_at_turn_start"] = s["rules"]
        s["adopted_this_turn"] = []
        s["current_player"] = None
        s["pending"] = ""
        if s["max_turns"] and s["turn"] > s["max_turns"]:
            s["game_over"] = True
            s["end_reason"] = "turn limit"
