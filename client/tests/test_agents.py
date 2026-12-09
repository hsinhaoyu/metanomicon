"""Agent seats against the real Scheme host, with a fake model client.

The fake client plays a script: each turn of the conversation is either a
tool call or a final answer. No model API is called.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest
from agent_framework import (
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    Content,
    FunctionInvocationLayer,
    Message,
)

from metanomicon import AgentConfig, AgentSeat, Host, ScriptedSeat, play
from metanomicon.agents import (
    as_message,
    as_speech,
    listed_actions,
    listed_recipients,
    record_digest,
    reply_problem,
    rules_index,
)

GOLD_BILL = ('(bill (explanation "Introduce gold.") '
             '(define-variable gold ((ada . 5) (bob . 5) (cy . 5)) "Each player\'s gold."))')

# A step is a tool call (name, arguments) or a final answer (a dict).
Step = tuple[str, dict] | dict


class FakeClient(FunctionInvocationLayer, ChatMiddlewareLayer, BaseChatClient):
    """Answers from a list of steps, shared across requests, and records
    every message list it was sent."""

    def __init__(self, steps: list[Step], seen: list[list[Message]],
                 function_invocation_configuration: dict | None = None) -> None:
        super().__init__(function_invocation_configuration=function_invocation_configuration)
        self.steps = steps
        self.seen = seen

    def _inner_get_response(self, *, messages: Sequence[Message], stream: bool,
                            options: Any, **kwargs: Any) -> Any:
        async def respond() -> ChatResponse:
            instructions = options.get("instructions") if options else None
            if isinstance(instructions, list):  # system blocks, for prompt caching
                instructions = "\n\n".join(b["text"] for b in instructions)
            self.seen.append(([Message("system", [instructions])] if instructions else [])
                             + list(messages))
            step = self.steps.pop(0) if self.steps else {"reply": "pass"}
            if isinstance(step, tuple):
                name, arguments = step
                content = Content.from_function_call(
                    call_id=f"call{len(self.seen)}", name=name, arguments=arguments)
                return ChatResponse(messages=Message("assistant", [content]))
            return ChatResponse(messages=Message("assistant", [json.dumps(step)]))
        return respond()


def fake_factory(steps: list[Step], seen: list[list[Message]]) -> Callable[[AgentConfig], Any]:
    def factory(config: AgentConfig) -> FakeClient:
        return FakeClient(steps, seen, {"max_function_calls": config.max_tool_calls + 2,
                                        "allow_concurrent_invocation": False})
    return factory


def texts(messages: list[Message]) -> str:
    return "\n".join(m.text for m in messages)


def tool_results(messages: list[Message]) -> list[str]:
    return [str(c.result) for m in messages for c in m.contents
            if c.type == "function_result"]


@pytest.fixture
def game(tmp_path: Path):
    host = Host.new_game(tmp_path / "game", ["ada", "bob", "cy"], max_turns=1)
    yield host
    host.close()


def test_agent_proposes_after_using_tools(game: Host) -> None:
    seen: list[list[Message]] = []
    steps: list[Step] = [
        ("read_rules", {"name": "winner"}),
        ("read_state", {}),
        ("simulate_bill", {"bill": GOLD_BILL, "answers": "((* vote yes))", "steps": 3}),
        {"reply": f"(propose {GOLD_BILL})", "note": "Proposed gold; bob seemed keen."},
        {"reply": "(to bob Vote yes and I owe you one.)", "note": ""},  # text is quoted
        {"reply": "Gold makes the game richer.", "note": ""},   # plain text is quoted
        {"reply": '(yes "It is my bill.")', "note": ""},
    ]
    lines: list[str] = []
    ada = AgentSeat("ada", AgentConfig(character="lawyer"), fake_factory(steps, seen),
                    output=lines.append)
    seats = {"ada": ada,
             "bob": ScriptedSeat("bob", {"vote": lambda r: "yes"}),
             "cy": ScriptedSeat("cy")}
    result = play(game, seats, output=lines.append)
    assert result is not None and result["reason"] == "turn limit"
    assert result["scores"] == "((ada . 4) (bob . 0) (cy . 0))"
    assert "The bill passes." in lines
    assert "ada: Gold makes the game richer." in lines

    # The private message reached bob alone; the public record shows only who wrote to whom.
    assert "ada sends a private message to bob." in lines
    assert "(private, to bob) Private message from ada: Vote yes and I owe you one." in lines
    assert "I owe you one" in (game.directory / "private" / "bob.scm").read_text()
    record = (game.directory / "record.scm").read_text()
    assert "(message ada bob)" in record and "owe you one" not in record

    # The first request's prompt carries the character, the record and the request.
    first = texts(seen[0])
    assert "You are the Lawyer." in first
    assert "## The request: choose-action, turn 1" in first
    assert "(game-started (ada bob cy))" in first
    assert "winner: The first player to reach 20 points wins" in first   # the rules index

    # Tool results came from the host: the rule, a brief state, a simulation.
    results = tool_results(seen[3])
    assert "first player to reach 20 points" in results[0]
    assert "(scores" in results[1] and "(prelude" not in results[1] and "(rules" not in results[1]
    assert "gold" in results[2]

    # The note went to the private notebook, which later prompts show.
    folder = game.directory / "agents"
    assert "Proposed gold" in (folder / "ada-notebook.md").read_text()
    assert "Proposed gold" in texts(seen[4])

    log = [json.loads(line) for line in (folder / "log.jsonl").read_text().splitlines()]
    events = [entry["event"] for entry in log]
    assert events.count("tool") == 3 and events.count("prompt") == 4 and events.count("reply") == 4


def test_unusable_reply_gets_one_retry(game: Host) -> None:
    seen: list[list[Message]] = []
    steps: list[Step] = [
        {"reply": "(propose (bill", "note": ""},          # unreadable
        {"reply": "(bribe bob)", "note": ""},              # not an offered action
    ]
    lines: list[str] = []
    ada = AgentSeat("ada", AgentConfig(character="lawyer"), fake_factory(steps, seen),
                    output=lines.append)
    seats = {"ada": ada, "bob": ScriptedSeat("bob"), "cy": ScriptedSeat("cy")}
    play(game, seats, output=lines.append)
    assert "Your reply could not be used: the game cannot read it" in texts(seen[1])
    assert "ada passes." in lines
    assert any("gives up; answering pass" in line for line in lines)


def test_tool_budget_and_output_limit(game: Host) -> None:
    seen: list[list[Message]] = []
    huge = "(let f ((n 0) (acc '())) (if (= n 5000) acc (f (+ n 1) (cons n acc))))"
    steps: list[Step] = [("run_scheme", {"expr": huge}), ("read_state", {"key": "phase"}),
                         ("read_state", {"key": "phase"}), ("read_state", {"key": "phase"}),
                         {"reply": "pass", "note": ""}]
    ada = AgentSeat("ada", AgentConfig(character="lawyer", max_tool_calls=2),
                    fake_factory(steps, seen), output=lambda s: None)
    seats = {"ada": ada, "bob": ScriptedSeat("bob"), "cy": ScriptedSeat("cy")}
    play(game, seats, output=lambda s: None)
    results = [r for messages in seen for r in tool_results(messages)][-4:]
    assert ";; ... cut:" in results[0]
    assert "tool budget used up" in results[-1]


def test_agent_failure_counts_as_passing(game: Host) -> None:
    def broken(config: AgentConfig) -> Any:
        raise RuntimeError("no network")
    lines: list[str] = []
    ada = AgentSeat("ada", AgentConfig(character="lawyer"), broken, output=lines.append)
    seats = {"ada": ada, "bob": ScriptedSeat("bob"), "cy": ScriptedSeat("cy")}
    play(game, seats, output=lines.append)
    assert "ada passes." in lines
    log = (game.directory / "agents" / "log.jsonl").read_text()
    assert "no network" in log


def test_reply_checks(game: Host) -> None:
    body = "((turn 1) (actions (propose pass)))"
    assert reply_problem("pass", "choose-action", body, game) is None
    assert reply_problem(f"(propose {GOLD_BILL})", "choose-action", body, game) is None
    assert "not one of the actions" in reply_problem("(bribe)", "choose-action", body, game)
    assert "exactly one" in reply_problem("pass pass", "choose-action", body, game)
    assert reply_problem('(no "too \\"clever\\" by half")', "vote", "", game) is None
    assert reply_problem("yes", "vote", "", game) is None
    assert reply_problem("maybe", "vote", "", game) is not None
    assert reply_problem('"Fine."', "debate", "", game) is None
    assert reply_problem("#f", "debate", "", game) is None
    assert reply_problem("fine", "debate", "", game) is not None
    assert listed_actions(body) == ["propose", "pass"]
    message_body = f"((bill {GOLD_BILL}) (proposer ada) (debate ()) (to (bob cy)) (limit 500))"
    assert listed_recipients(message_body) == ["bob", "cy"]
    assert reply_problem('(to bob "Deal?")', "message", message_body, game) is None
    assert reply_problem("#f", "message", message_body, game) is None
    assert "not a seat you can write to" in reply_problem('(to ada "Me.")', "message",
                                                         message_body, game)
    assert reply_problem("Deal?", "message", message_body, game) is not None


def test_private_messages_reach_the_prompt(game: Host) -> None:
    assert as_message("(to bob let's deal)") == '(to bob "let\'s deal")'
    assert as_message('(to bob "Quoted.")') == '(to bob "Quoted.")'
    assert as_message("#f") == "#f"
    seat = AgentSeat("cy", AgentConfig(character="trickster"))
    seat.host = game
    assert "(none)" in seat.prompt({"kind": "vote", "turn": 1, "body": ""}, game)
    seat.receive_private("Private message from ada: Vote yes.", 3)
    prompt = seat.prompt({"kind": "vote", "turn": 3, "body": ""}, game)
    assert "## Private messages to you" in prompt
    assert "- turn 3: Private message from ada: Vote yes." in prompt


def test_unknown_character() -> None:
    with pytest.raises(ValueError, match="no character 'pirate'"):
        AgentSeat("ada", AgentConfig(character="pirate"))


def test_record_digest_skips_repeated_notices(tmp_path: Path) -> None:
    (tmp_path / "record.scm").write_text(
        ';; The public record of the game\n(game-started (ada bob))\n\n'
        '(notice all "Turn 1: ada to act.")\n\n(pass ada)\n\n(notice all "ada passes.")\n')
    digest = record_digest(tmp_path)
    assert digest == '(game-started (ada bob))\n(notice all "Turn 1: ada to act.")\n(pass ada)'
    assert record_digest(tmp_path, limit=30).startswith(";; ... earlier record omitted")


def test_brief_views(game: Host) -> None:
    amend = ('(bill (explanation "Ten points win.") (amend-rule winner (lambda (state) #f) '
             '"Nobody wins."))')
    sim = game.simulate(amend, seat="ada", steps=1, brief=True)
    assert sim["ok"], sim
    assert "(rules-changed (added-or-amended winner) (repealed))" in sim["state"]
    assert "(prelude" not in sim["state"] and "(lambda (state) #f)" not in sim["state"]
    past = game.read_past_state(0, brief=True)["value"]
    assert "(scores" in past and "(prelude" not in past and "(rules" not in past
    assert game.read_past_state(0, "turn")["value"] == "1"


def test_speeches_and_rules_index(game: Host) -> None:
    assert as_speech("Fine by me.") == '"Fine by me."'
    assert as_speech('He said "no".') == '"He said \\"no\\"."'
    assert as_speech('"Already quoted."') == '"Already quoted."'
    assert as_speech("#f") == "#f"
    assert as_speech('"Fair" is a word.') == '"\\"Fair\\" is a word."'
    index = rules_index(game).splitlines()
    assert len(index) == 40
    assert 'parse-vote: Reads a vote: yes, no, (yes "reason") or (no "reason").' in index[
        [line.split(":")[0] for line in index].index("parse-vote")]


def test_a_seat_can_name_its_own_model() -> None:
    import argparse
    from metanomicon.cli import agent_spec
    args = argparse.Namespace(model="claude-sonnet-5-5")
    assert agent_spec("agent:lawyer@claude-opus-5-5", args) == ("lawyer", "claude-opus-5-5")
    assert agent_spec("agent:steward", args) == ("steward", "claude-sonnet-5-5")
