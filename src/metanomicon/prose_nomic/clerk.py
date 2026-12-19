"""The Clerk: a model that runs a Prose Nomic game by reading its rules.

The Clerk is the counterpart of Code Nomic's Scheme engine. Each step it
gets the rules, the state, the recent record and the replies to its last
requests, and returns a ClerkStep: what to record, what changes, and what
to ask whom next. The program around it carries the step out.
"""

from __future__ import annotations

import json
import random
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..common.llm import (AgentConfig, ServiceUnavailable, is_account_error, make_client,
                          run_request, run_structured)
from ..common.models import BUILTIN_DEFAULTS, default_model
from ..common.paths import prose_nomic_home
from .game import ProseGame

CLERK_FILE = "prompts/clerk.md"
DEFAULT_CLERK_MODEL = BUILTIN_DEFAULTS["clerk"]   # when models.toml names no default
RECORD_LIMIT = 16_000
DICE = 6  # throws offered per step, when the rules mention dice
_DICE_WORDS = re.compile(r"\b(die|dice)\b", re.I)

ADOPTED_HEADING = ("## Rule changes adopted this turn (when they take effect is for the "
                   "rules to say)\n")


class ClerkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seat: str = Field(description="The seat asked.")
    kind: Literal["action", "message", "debate", "vote", "judgment", "reading", "other"]
    text: str = Field(description="What the seat is asked and how to answer.")
    limit: int | None = Field(default=None, description="For a message: the most characters allowed.")


class RuleChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["enact", "amend", "repeal", "transmute"]
    number: int = Field(description="The rule's number; 0 to enact under the next unused number.")
    text: str = Field(default="", description="For enact and amend: the rule's full text as adopted.")
    mutable: bool | None = Field(default=None, description="For enact and transmute: whether the rule is mutable after.")
    new_number: int | None = Field(default=None, description=(
        "For amend and transmute: the number the rule takes afterwards, when the rules give a "
        "changed rule a new number; omit to keep its number."))


class ScoreSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seat: str
    points: int = Field(description="The seat's new total.")


class LedgerSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str
    value: str = Field(description="The new value; empty to delete the entry.")


class ClerkStep(BaseModel):
    model_config = ConfigDict(extra="forbid")
    basis: str = Field(description="The rules this step applies, in a sentence or two, for the log.")
    record: list[str] = Field(default_factory=list, description="Entries for the public record.")
    requests: list[ClerkRequest] = Field(default_factory=list, description="What to ask whom now.")
    scores: list[ScoreSet] = Field(default_factory=list, description="New totals for seats whose score changed.")
    rule_changes: list[RuleChange] = Field(default_factory=list, description="Changes adopted in this step.")
    ledger: list[LedgerSet] = Field(default_factory=list, description="Other values the rules make you keep.")
    phase: str = Field(description="Where the game now stands, for your next step.")
    pending: str | None = Field(default=None, description='The proposal now on the table; "" for none; omit to keep it.')
    current_player: str | None = Field(default=None, description="Whose turn it is, when a turn starts.")
    turn_ends: bool = Field(default=False, description="The current turn is over.")
    game_over: bool = Field(default=False, description="The rules say the game has ended.")
    winners: list[str] = Field(default_factory=list,
                               description="When the game ends: every seat that wins (several if the rules let a win be shared; none if nobody wins).")


@dataclass
class ClerkConfig:
    # PROVIDER/MODEL, an alias or a bare claude-... name: see common/models.py
    model: str = field(default_factory=lambda: default_model("clerk"))
    max_tokens: int = 16_000
    time_limit: float = 600.0
    cache_prompts: bool = True


    def agent_config(self) -> AgentConfig:
        return AgentConfig(character="clerk", model=self.model, max_tool_calls=0,
                           time_limit=self.time_limit, max_tokens=self.max_tokens,
                           cache_prompts=self.cache_prompts)


def clerk_client(config: ClerkConfig) -> Any:
    return make_client(config.agent_config())


def format_replies(replies: list[dict]) -> str:
    if not replies:
        return "(none)"
    lines = []
    for r in replies:
        line = f"- {r['seat']} ({r['kind']}): {r['reply']}"
        if r.get("dispute"):
            line += f"\n  DISPUTE raised by {r['seat']}: {r['dispute']}"
        lines.append(line)
    return "\n".join(lines)


class Clerk:
    def __init__(self, config: ClerkConfig | None = None,
                 client_factory: Callable[[ClerkConfig], Any] = clerk_client,
                 output: Callable[[str], None] = print) -> None:
        self.config = config or ClerkConfig()
        self.client_factory = client_factory
        self.output = output
        self.instructions = (prose_nomic_home() / CLERK_FILE).read_text(encoding="utf-8")
        self.game: ProseGame | None = None

    def log(self, event: str, **fields: Any) -> None:
        if self.game is None:
            return
        folder = self.game.directory / "clerk"
        folder.mkdir(exist_ok=True)
        entry = {"time": round(time.time(), 3), "turn": self.game.state["turn"],
                 "step": self.game.step_number + 1, "event": event, **fields}
        with (folder / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def prompt(self, game: ProseGame, replies: list[dict], notes: list[str]) -> str:
        parts = [
            "## The rules as they stood at the start of this turn\n" + game.rules_in_effect(),
            ADOPTED_HEADING + game.adopted_this_turn(),
            "## The state\n" + game.summary() + f"\nPhase (your note from last step): {game.state['phase']}",
            "## The public record, most recent last\n" + game.record_tail(RECORD_LIMIT),
            "## Replies to your last requests\n" + format_replies(replies),
        ]
        if _DICE_WORDS.search(game.rules_in_effect() + game.adopted_this_turn()):
            throws = [random.randint(1, 6) for _ in range(DICE)]
            self.log("dice", throws=throws)
            parts.append("## Dice\nIf the rules call for throwing a die in this step, use these "
                         "throws of a fair six-sided die, in order, one per throw: "
                         + ", ".join(map(str, throws)))
        if notes:
            parts.append("## Notes from the program\n" + "\n".join(f"- {n}" for n in notes))
        parts.append("Return the next step.")
        return "\n\n".join(parts)

    def step(self, game: ProseGame, replies: list[dict], notes: list[str]) -> ClerkStep | None:
        self.game = game

        def check(step: ClerkStep) -> str | None:
            problems = game.problems(step)
            return "; ".join(problems) if problems else None

        try:
            return run_request(
                self.client_factory(self.config),
                lambda client: run_structured(client, self.instructions,
                                              self.prompt(game, replies, notes), ClerkStep,
                                              name="clerk", max_tokens=self.config.max_tokens,
                                              cache=self.config.agent_config().caching(),
                                              check=check, log=self.log),
                timeout=self.config.time_limit + 120)
        except Exception as e:  # recorded; the loop decides what to do
            self.log("failure", error=f"{type(e).__name__}: {e}")
            if is_account_error(e):  # no use trying again: stop the game now
                raise ServiceUnavailable(f"the Clerk: {type(e).__name__}: {e}") from e
            self.output(f"!! the Clerk failed: {type(e).__name__}: {str(e)[:200]}")
            return None

