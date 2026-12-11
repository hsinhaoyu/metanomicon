"""End to end: the Python client plays a short game against the real Scheme host."""

from pathlib import Path

from metanomicon.code_nomic import Host, HumanSeat, ScriptedSeat, play

GOLD_BILL = """(bill
  (explanation "Introduce gold.")
  (define-variable gold ((ada . 5) (bob . 5) (cy . 5)) "Each player's gold."))"""


def test_scripted_game(tmp_path: Path) -> None:
    game = tmp_path / "game"
    host = Host.new_game(game, ["ada", "bob", "cy"], max_turns=3)
    seats = {
        "ada": ScriptedSeat("ada", {"choose-action": [f"(propose {GOLD_BILL})"],
                                    "vote": lambda r: "yes"}),
        "bob": ScriptedSeat("bob", {"debate": ['"Gold is good."'], "vote": lambda r: "(yes \"why not\")"}),
        "cy": ScriptedSeat("cy"),
    }
    lines: list[str] = []
    try:
        # queries work before the first reply
        assert host.run_scheme("(var state 'scores)")["value"] == "((ada . 0) (bob . 0) (cy . 0))"
        result = play(host, seats, output=lines.append)
        assert result is not None
        assert result["reason"] == "turn limit"
        assert result["scores"] == "((ada . 4) (bob . 1) (cy . 1))"
    finally:
        host.close()

    assert "The bill passes." in lines
    assert "bob: Gold is good." in lines
    record = (game / "record.scm").read_text()
    assert "(result #t)" in record
    assert "(vote bob yes \"why not\")" in record
    assert len(list((game / "steps").glob("*.scm"))) > 5


def test_resume_and_simulate(tmp_path: Path) -> None:
    game = tmp_path / "game"
    host = Host.new_game(game, ["ada", "bob"], max_turns=2)
    first = host.next_message()
    assert first["type"] == "hello"
    sim = host.simulate(GOLD_BILL, seat="ada", steps=2)
    assert sim["ok"], sim
    assert "gold" in sim["state"]
    host.close()  # stop while ada is being asked to act

    host = Host.resume_game(game)
    seats = {"ada": ScriptedSeat("ada"), "bob": ScriptedSeat("bob")}
    try:
        result = play(host, seats, output=lambda s: None)
        assert result is not None and result["reason"] == "turn limit"
    finally:
        host.close()


def test_human_seat_commands(tmp_path: Path) -> None:
    game = tmp_path / "game"
    host = Host.new_game(game, ["ada", "bob"], max_turns=1)
    typed = iter(["help", "rules accept?", "eval (+ 1 2)", "state turn", "pass"])
    shown: list[str] = []
    seats = {"ada": HumanSeat("ada", input_fn=lambda prompt: next(typed), output_fn=shown.append),
             "bob": ScriptedSeat("bob")}
    try:
        result = play(host, seats, output=shown.append)
    finally:
        host.close()
    assert result is not None
    assert "3" in shown
    assert any("simple majority" in s for s in shown)


def test_a_query_longer_than_a_chibi_line(tmp_path: Path) -> None:
    """Chibi's read-line splits lines over 8191 characters; the host must
    read a long query whole (ai-game4 hung on a long simulated bill)."""
    host = Host.new_game(tmp_path / "game", ["ada", "bob"], max_turns=1)
    try:
        host.next_message()          # hello
        long_text = "x" * 20_000
        result = host.run_scheme(f'(string-length "{long_text}")')
        assert result["value"] == "20000"
    finally:
        host.close()
