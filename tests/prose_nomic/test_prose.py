"""Prose Nomic, with a fake model playing the Clerk (and one agent seat)."""

import json
from pathlib import Path
from typing import Any

import pytest
from fake_model import FakeClient, texts

from metanomicon.common.llm import AgentConfig
from metanomicon.prose_nomic import (Clerk, ProseAgentSeat, ProseGame, ScriptedProseSeat,
                               initial_rules, play, with_target)
from metanomicon.prose_nomic.seats import parse_message

NEW_RULE = "Each player scores 1 extra point whenever a proposal they voted for is adopted."


def clerk_with(steps: list, seen: list) -> Clerk:
    return Clerk(client_factory=lambda config: FakeClient(steps, seen), output=lambda line: None)


def one_turn_steps() -> list:
    ask_all = lambda kind, text: [{"seat": s, "kind": kind, "text": text,
                                   **({"limit": 500} if kind == "message" else {})}
                                  for s in ("ada", "bob", "cy")]
    return [
        # a step the program cannot carry out goes back to the Clerk once
        {"basis": "start", "phase": "turn 1", "requests": [{"seat": "zed", "kind": "action", "text": "Go."}]},
        {"basis": "start", "phase": "turn 1, waiting for ada", "current_player": "ada",
         "requests": [{"seat": "ada", "kind": "action", "text": "Your turn: propose or pass."}]},
        {"basis": "valid", "phase": "turn 1, messages", "pending": NEW_RULE,
         "record": ["Ada's proposal is a valid enactment."], "requests": ask_all("message", "One message, or none.")},
        {"basis": "debate", "phase": "turn 1, debate",
         "requests": [{"seat": s, "kind": "debate", "text": "Speak or stay silent."} for s in ("bob", "cy", "ada")]},
        {"basis": "vote", "phase": "turn 1, vote", "requests": ask_all("vote", "Vote for or against.")},
        {"basis": "adopted 3-0", "phase": "turn 1 over", "record": ["Adopted 3 to 0 as rule 210."],
         "rule_changes": [{"kind": "enact", "number": 0, "text": NEW_RULE}],
         "scores": [{"seat": "ada", "points": 4}], "pending": "", "turn_ends": True},
    ]


def test_initial_rules() -> None:
    rules = initial_rules()
    numbers = [r["number"] for r in rules]
    assert numbers[0] == 101 and 111 in numbers and 201 in numbers and 209 in numbers
    assert all(not r["mutable"] for r in rules if r["number"] < 200)
    assert all(r["mutable"] for r in rules if r["number"] > 200)


def test_suber_ruleset() -> None:
    from metanomicon.common.paths import prose_nomic_home, ruleset_path
    rules = initial_rules(ruleset_path(prose_nomic_home(), "suber", "initial-rules.md", ".md"))
    by_number = {r["number"]: r for r in rules}
    assert len(rules) == 29 and sum(r["mutable"] for r in rules) == 13
    # a rule's later paragraphs stay with it; the heading after 116 ends it
    assert by_number[213]["text"].endswith("This rule takes precedence over every other rule "
                                           "determining the winner.")
    assert "Mutable" not in by_number[116]["text"]
    assert by_number[208]["text"] == "The winner is the first player to achieve 100 (positive) points."
    with pytest.raises(ValueError, match="--target"):
        with_target(rules, 30)


def test_parse_message() -> None:
    seats = ["ada", "bob", "cy"]
    assert parse_message("to bob: deal?", "ada", seats) == ("bob", "deal?")
    assert parse_message("To Bob: deal?", "ada", seats) is None      # names are exact
    assert parse_message("to ada: me", "ada", seats) is None
    assert parse_message("none", "ada", seats) is None


def test_a_turn_run_by_the_clerk(tmp_path: Path) -> None:
    game = ProseGame.new(tmp_path / "game", ["ada", "bob", "cy"], max_turns=1)
    seen: list = []
    seats = {
        "ada": ScriptedProseSeat("ada", {"action": [f"Enact a new rule: {NEW_RULE}"],
                                         "message": ["to bob: Vote for and I owe you one."],
                                         "debate": ["It rewards agreement."], "vote": ["for"]}),
        "bob": ScriptedProseSeat("bob", {"message": ["to zed: nobody"], "vote": ["for, why not"]}),
        "cy": ScriptedProseSeat("cy", {"vote": [{"reply": "for", "dispute": "Rule 109 is not met."}]}),
    }
    lines: list[str] = []
    result = play(game, clerk_with(one_turn_steps(), seen), seats, output=lines.append)
    assert result == {"winners": [], "reason": "turn limit", "scores": {"ada": 4, "bob": 0, "cy": 0},
                      "turn": 2}

    rules = {r["number"]: r for r in game.state["rules"]}
    assert rules[210] == {"number": 210, "text": NEW_RULE, "mutable": True}
    assert 210 in {r["number"] for r in game.state["rules_at_turn_start"]}   # turn 2 starts with it

    # the bad first step went back to the Clerk, with the problem
    assert "zed" in texts(seen[1]) and "could not be used" in texts(seen[1])

    # the message reached bob alone; the record and the Clerk saw only who wrote to whom
    assert "I owe you one" in (game.directory / "private" / "bob.md").read_text()
    assert seats["bob"].received == ["Private message from ada: Vote for and I owe you one."]
    record = game.record_text()
    assert "ada sent a private message to bob." in record and "owe you one" not in record
    assert "bob sent a private message" not in record           # to zed: not a seat
    assert all("owe you one" not in texts(m) for m in seen)
    assert "(sent a private message to bob)" in texts(seen[3])

    # speeches, votes, disputes and the Clerk's entries are public
    assert "ada speaks: It rewards agreement." in record and "bob votes: for, why not" in record
    assert "cy calls for judgment: Rule 109 is not met." in record
    assert "Adopted 3 to 0 as rule 210." in record
    assert "DISPUTE raised by cy" in texts(seen[-1])

    steps = sorted((game.directory / "steps").glob("*.json"))
    assert len(steps) == 5
    assert json.loads(steps[-1].read_text())["state"]["turn"] == 2

    # a saved game loads again
    again = ProseGame.load(game.directory)
    assert again.state["scores"] == {"ada": 4, "bob": 0, "cy": 0} and again.step_number == 5


def test_the_program_ends_a_turn_that_never_ends(tmp_path: Path) -> None:
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"], max_turns=1)
    steps = [{"basis": "thinking", "phase": "still turn 1"} for _ in range(5)]
    result = play(game, clerk_with(steps, []), {"ada": ScriptedProseSeat("ada"),
                                                "bob": ScriptedProseSeat("bob")},
                  output=lambda line: None, max_steps_per_turn=3)
    assert result is not None and result["reason"] == "turn limit"
    assert "did not finish turn 1 in 3 steps" in game.record_text()


def test_a_failing_clerk_stops_the_game(tmp_path: Path) -> None:
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    steps: list[Any] = [{"not": "a step"}] * 10
    result = play(game, clerk_with(steps, []), {"ada": ScriptedProseSeat("ada"),
                                                "bob": ScriptedProseSeat("bob")},
                  output=lambda line: None, max_failures=2)
    assert result is None and not game.state["game_over"]


def test_agent_seat_answers_a_message(tmp_path: Path) -> None:
    game = ProseGame.new(tmp_path / "game", ["ada", "bob", "cy"])
    seen: list = []
    steps: list[Any] = [
        ("read_record", {"turn": 1}),
        {"reply": "Bob, vote with me.", "note": ""},                       # not a message: retried
        {"reply": "to bob: Vote with me and I back your next one.", "note": "Courting bob."},
    ]
    ada = ProseAgentSeat("ada", AgentConfig(character="player"),
                         lambda config: FakeClient(steps, seen), output=lambda line: None)
    answer = ada.respond({"seat": "ada", "kind": "message", "text": "One message, or none.",
                          "limit": 500, "turn": 1}, game)
    assert answer == {"reply": "to bob: Vote with me and I back your next one.", "dispute": ""}
    first = texts(seen[0])
    assert "You are the Player." in first and "The Clerk asks you" in first
    assert "202. (mutable) On their turn a player" in first          # the rules in effect
    assert "The game begins." in texts(seen[1])                       # the tool's result
    assert "could not be used" in texts(seen[2])
    assert "Courting bob." in (game.directory / "agents" / "ada-notebook.md").read_text()


def test_a_shared_win(tmp_path: Path) -> None:
    game = ProseGame.new(tmp_path / "game", ["ada", "bob", "cy"])
    steps = [{"basis": "rule 210(a)", "phase": "over", "record": ["ada and bob share the win."],
              "scores": [{"seat": "ada", "points": 4}, {"seat": "bob", "points": 4}],
              "game_over": True, "winners": ["ada", "bob"]}]
    lines: list[str] = []
    result = play(game, clerk_with(steps, []), {s: ScriptedProseSeat(s) for s in ("ada", "bob", "cy")},
                  output=lines.append)
    assert result is not None and result["winners"] == ["ada", "bob"] and result["reason"] == "won"
    assert lines[-1].startswith("Game over: ada and bob share the win.")


def test_players_are_told_there_is_nothing_to_test() -> None:
    from metanomicon.prose_nomic.seats import load_prose_instructions
    text = load_prose_instructions(AgentConfig(character="steward"))
    assert "never claim to have tested or run one" in text


def test_target_rewrites_rule_207_only() -> None:
    rules = initial_rules()
    changed = with_target(rules, 10)
    by_number = {r["number"]: r for r in changed}
    assert "reaches 10 points or more" in by_number[207]["text"]
    assert "reaches 20 points" in {r["number"]: r for r in rules}[207]["text"]
    assert [r for r in changed if r["number"] != 207] == [r for r in rules if r["number"] != 207]


class WatchingSeat(ScriptedProseSeat):
    """A scripted seat that notes what it could see when it answered."""

    def __init__(self, name: str, script: dict) -> None:
        super().__init__(name, script)
        self.saw: dict[str, tuple[str, list[str]]] = {}

    def respond(self, request: dict, game: ProseGame) -> dict:
        self.saw[request["kind"]] = (game.record_text(), list(self.received))
        return super().respond(request, game)


def test_requests_made_at_once_are_answered_blind(tmp_path: Path) -> None:
    """Every seat answers a step's requests before any answer is recorded
    or delivered: nobody sees an earlier vote or holds an earlier message."""
    game = ProseGame.new(tmp_path / "game", ["ada", "bob", "cy"], max_turns=1)
    seats = {
        "ada": WatchingSeat("ada", {"action": [f"Enact a new rule: {NEW_RULE}"],
                                    "message": ["to cy: Vote for."], "vote": ["for"]}),
        "bob": WatchingSeat("bob", {"message": ["to cy: Vote against."], "vote": ["against"]}),
        "cy": WatchingSeat("cy", {"vote": ["for"]}),
    }
    play(game, clerk_with(one_turn_steps(), []), seats, output=lambda line: None)
    for name in ("bob", "cy"):
        record, _ = seats[name].saw["vote"]
        assert "ada votes" not in record and "bob votes" not in record
    _, cy_held = seats["cy"].saw["message"]
    assert cy_held == []                       # the messages arrived after cy wrote
    assert seats["cy"].received == ["Private message from ada: Vote for.",
                                    "Private message from bob: Vote against."]
    record = game.record_text()
    assert record.index("ada votes: for") < record.index("bob votes: against") < record.index("cy votes: for")


def test_the_record_shows_whole_turns_and_read_record_gives_the_rest(tmp_path: Path, monkeypatch) -> None:
    import asyncio

    from metanomicon.prose_nomic import seats as seats_module

    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    for turn in (1, 2, 3):
        game.record(f"Turn {turn} begins.")
        if turn == 2:
            game.record("## Turn 2")          # a Clerk entry that repeats the heading
        game.record(f"Turn {turn}: " + "x" * 400)
        if turn < 3:
            game.end_turn()
    assert game.record_text().count("## Turn 2") == 1
    assert game.record_turn(2).startswith("Turn 2 begins.")

    text, first = game.recent_record(1000)       # room for two turns, not three
    assert first == 2 and "## Turn 2" in text and "## Turn 1" not in text
    text, first = game.recent_record(100)        # the current turn alone, cut
    assert first == 4 and text.startswith("... the start of this turn is omitted")

    seat = ProseAgentSeat("ada", AgentConfig(character="lawyer", max_tool_calls=1),
                          client_factory=lambda config: None)
    seat.game = game
    request = {"kind": "vote", "turn": 3, "text": "Vote."}
    assert "## The public record, most recent last (the whole game so far)" in seat.prompt(request, game)
    monkeypatch.setattr(seats_module, "RECORD_LIMIT", 1000)
    prompt = seat.prompt(request, game)
    assert "(turns 2 to 3 in full; read turns 1 to 1 with read_record)" in prompt
    assert seat._first_shown == 2
    read = {t.name: t for t in seat.tools()}["read_record"]
    run = lambda turn: " ".join(c.text for c in asyncio.run(read.invoke(turn=turn)))
    assert "already in full in your prompt" in str(run(3)) and seat._calls == 0
    assert "has not happened yet" in str(run(9)) and seat._calls == 0
    assert "Turn 1 begins." in str(run(1)) and seat._calls == 1
    assert "No tool calls left" in str(run(1))


def test_a_reading_goes_on_the_record(tmp_path: Path) -> None:
    from metanomicon.prose_nomic.play import carry_out
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    seats = {"ada": ScriptedProseSeat("ada"), "bob": ScriptedProseSeat("bob")}
    told = carry_out(game, seats, {"seat": "ada", "kind": "reading", "text": "How many votes?"},
                     {"reply": "More than half, by rule 114.", "dispute": ""}, lambda line: None)
    assert told["reply"] == "More than half, by rule 114."
    assert "ada reads the rules: More than half, by rule 114." in game.record_text()


def test_an_amended_rule_can_take_a_new_number(tmp_path: Path) -> None:
    from metanomicon.prose_nomic.clerk import ClerkStep
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    step = ClerkStep.model_validate({
        "basis": "rule 108", "phase": "turn 1",
        "rule_changes": [{"kind": "amend", "number": 206, "text": "Scoring is now different.",
                          "new_number": 301}]})
    assert game.problems(step) == []
    game.apply(step)
    by_number = {r["number"]: r for r in game.state["rules"]}
    assert 206 not in by_number and by_number[301]["text"] == "Scoring is now different."
    assert by_number[301]["mutable"]
    assert "amended rule 206 (now rule 301)" in game.adopted_this_turn()
    # a number in use, or on the wrong kind of change, is refused and skipped
    clash = ClerkStep.model_validate({
        "basis": "x", "phase": "turn 1",
        "rule_changes": [{"kind": "amend", "number": 301, "text": "Again.", "new_number": 101},
                         {"kind": "repeal", "number": 202, "new_number": 302}]})
    assert len(game.problems(clash)) == 2
    game.apply(clash)
    by_number = {r["number"]: r for r in game.state["rules"]}
    assert by_number[301]["text"] == "Scoring is now different." and 202 in by_number


CREDIT_ERROR = ("Invalid Anthropic request: 400 Your credit balance is too low to access the "
                "Anthropic API. Please go to Plans & Billing to upgrade or purchase credits.")


def test_an_account_error_stops_the_game_and_leaves_the_request_open(tmp_path: Path) -> None:
    from metanomicon.common.llm import ServiceUnavailable

    def no_credit(config: AgentConfig) -> Any:
        try:
            raise RuntimeError(CREDIT_ERROR)
        except RuntimeError as e:  # as the client raises it: wrapped
            raise ValueError("Invalid request") from e

    game = ProseGame.new(tmp_path / "game", ["ada", "bob"], max_turns=1)
    ada = ProseAgentSeat("ada", AgentConfig(character="player"), no_credit, output=lambda line: None)
    request = {"seat": "ada", "kind": "action", "text": "Your turn.", "turn": 1}
    with pytest.raises(ServiceUnavailable):
        ada.respond(request, game)

    # in a game: the step's request stays open and nothing is put on the record for ada
    steps = [{"basis": "start", "phase": "turn 1, waiting for ada", "current_player": "ada",
              "requests": [{"seat": "ada", "kind": "action", "text": "Your turn."}]}]
    seats = {"ada": ada, "bob": ScriptedProseSeat("bob")}
    with pytest.raises(ServiceUnavailable):
        play(game, clerk_with(steps, []), seats, output=lambda line: None)
    saved = json.loads((game.directory / "state.json").read_text())
    assert [r["seat"] for r in saved["outstanding"]] == ["ada"]
    assert "ada (action)" not in game.record_text()


def test_other_seat_failures_still_give_the_default_answer(tmp_path: Path) -> None:
    def broken(config: AgentConfig) -> Any:
        raise RuntimeError("connection reset")
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    ada = ProseAgentSeat("ada", AgentConfig(character="player"), broken, output=lambda line: None)
    answer = ada.respond({"seat": "ada", "kind": "vote", "text": "Vote.", "turn": 1}, game)
    assert answer == {"reply": "against", "dispute": ""}


def test_an_account_error_stops_the_clerk_at_once(tmp_path: Path) -> None:
    from metanomicon.common.llm import ServiceUnavailable

    def no_credit(config: Any) -> Any:
        raise RuntimeError(CREDIT_ERROR)
    game = ProseGame.new(tmp_path / "game", ["ada", "bob"])
    clerk = Clerk(client_factory=no_credit, output=lambda line: None)
    with pytest.raises(ServiceUnavailable):
        clerk.step(game, [], [])


def test_is_account_error() -> None:
    from metanomicon.common.llm import is_account_error
    assert is_account_error(RuntimeError(CREDIT_ERROR))
    assert is_account_error(RuntimeError("401 authentication_error: invalid x-api-key"))
    assert not is_account_error(RuntimeError("timed out"))
    assert not is_account_error(TimeoutError())


def test_end_of_input_at_a_human_seat_stops_the_game(tmp_path):
    """Ctrl-D must not answer for the player (it used to pass their turn)."""
    from metanomicon.prose_nomic.seats import HumanProseSeat

    def typed(prompt):
        raise EOFError

    seat = HumanProseSeat("ada", input_fn=typed, output_fn=lambda text: None)
    with pytest.raises(EOFError):
        seat.respond({"kind": "action", "turn": 1, "text": "Your turn."}, game=None)
