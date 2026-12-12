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


_RULE_START = re.compile(r"\s*\**(\d+)\.\**\s+(.*)", re.S)


def initial_rules(path: Path | None = None) -> list[dict]:
    """Reads the numbered rules from a rules file (default: the game's
    initial-rules.md). A rule starts with its number ("101." or "**101.**")
    and runs, paragraph by paragraph, until the next rule, a heading or a
    horizontal rule; text before the first rule is not part of any rule.
    Rules from 201 on start mutable."""
    path = path or prose_nomic_home() / RULES_FILE
    text = path.read_text(encoding="utf-8")
    rules: list[dict] = []
    current: dict | None = None
    for block in re.split(r"\n\s*\n", text):
        stripped = block.strip()
        if not stripped:
            continue
        if stripped.startswith("#") or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            current = None
            continue
        match = _RULE_START.match(block)
        if match:
            number = int(match.group(1))
            current = {"number": number, "text": " ".join(match.group(2).split()),
                       "mutable": number >= 201}
            rules.append(current)
        elif current is not None:
            current["text"] += "\n\n" + " ".join(stripped.split())
    if not rules:
        raise ValueError(f"no numbered rules in {path}")
    numbers = [r["number"] for r in rules]
    if len(set(numbers)) != len(numbers):
        raise ValueError(f"a rule number appears twice in {path}")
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
                raise ValueError(f"rule {TARGET_RULE} does not say \"reaches N points or more\"; "
                                 "--target works only with rules that do")
            rule = {**rule, "text": text}
        out.append(rule)
    if not any(r["number"] == TARGET_RULE for r in rules):
        raise ValueError(f"there is no rule {TARGET_RULE}; --target works only with rules that have one")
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
            new_number = getattr(c, "new_number", None)
            if new_number is not None:
                if c.kind not in ("amend", "transmute"):
                    found.append(f"new_number on a {c.kind}; only amend and transmute take one")
                elif new_number < 1:
                    found.append(f"new number {new_number} for rule {c.number} is not a rule number")
                elif new_number != c.number and new_number in numbers:
                    found.append(f"rule {c.number} cannot take number {new_number}, which is in use")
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
        skipped_changes = {id(c) for c in step.rule_changes if self._bad_new_number(c, s["rules"])}
        for c in step.rule_changes:
            if id(c) in skipped_changes:
                continue
            if c.kind == "enact" and c.number not in rules and c.text.strip():
                number = c.number or (max(rules) + 1 if rules else 1)
                rules[number] = {"number": number, "text": c.text.strip(),
                                 "mutable": True if c.mutable is None else c.mutable}
                s["adopted_this_turn"].append(f"enacted rule {number}")
            elif c.kind == "amend" and c.number in rules and c.text.strip():
                rules[c.number]["text"] = c.text.strip()
                moved = self._renumber(rules, c)
                s["adopted_this_turn"].append(f"amended rule {c.number}{moved}: {c.text.strip()}")
            elif c.kind == "repeal" and c.number in rules:
                del rules[c.number]
                s["adopted_this_turn"].append(f"repealed rule {c.number}")
            elif c.kind == "transmute" and c.number in rules and c.mutable is not None:
                rules[c.number]["mutable"] = c.mutable
                moved = self._renumber(rules, c)
                s["adopted_this_turn"].append(
                    f"transmuted rule {c.number}{moved}: now {'mutable' if c.mutable else 'immutable'}")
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

    @staticmethod
    def _bad_new_number(change: Any, rules: list[dict]) -> bool:
        """A new number that cannot be given: such a change is skipped whole."""
        new = getattr(change, "new_number", None)
        if new is None:
            return False
        numbers = {r["number"] for r in rules}
        return (change.kind not in ("amend", "transmute") or new < 1
                or (new != change.number and new in numbers))

    @staticmethod
    def _renumber(rules: dict[int, dict], change: Any) -> str:
        """Moves a changed rule to its new number, if it has one; returns
        a note for the list of changes ("" when it keeps its number)."""
        new = getattr(change, "new_number", None)
        if new is None or new == change.number or new in rules:
            return ""
        rule = rules.pop(change.number)
        rule["number"] = new
        rules[new] = rule
        return f" (now rule {new})"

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
