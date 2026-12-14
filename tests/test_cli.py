"""The game folder records its seats, so resume needs no --seat."""

import argparse
import json
from pathlib import Path

from metanomicon.common.llm import DEFAULT_MODEL
from metanomicon.cli import load_setup, main, resolve_options, seat_specs


def test_new_saves_the_setup_and_resume_reads_it(tmp_path: Path) -> None:
    game = tmp_path / "game"
    main(["code", "new", str(game), "--seat", "ada=passer", "--seat", "bob=supporter",
          "--max-turns", "2", "--tool-calls", "4"])
    setup = load_setup(game)
    assert setup is not None
    assert setup["seats"] == [{"name": "ada", "kind": "passer"},
                               {"name": "bob", "kind": "supporter"}]
    assert setup["options"]["tool_calls"] == 4
    assert setup["options"]["max_tokens"] == 8_000
    # resume with no --seat takes the saved seats and options
    main(["code", "resume", str(game)])
    again = json.loads((game / "seats.json").read_text())
    assert again == setup


def test_agent_seats_are_saved_with_their_model() -> None:
    args = argparse.Namespace(model=None, max_tokens=None, tool_calls=None, time_limit=None)
    resolve_options(args, {"tool_calls": 4})
    assert args.tool_calls == 4 and args.model == DEFAULT_MODEL
    specs = seat_specs(["ada=agent:player@claude-opus-5-5", "bob=agent:tinkerer", "cy=human"], args)
    # saved as PROVIDER/MODEL, so the setup says which provider each seat used
    assert specs == [{"name": "ada", "kind": "agent:player@anthropic/claude-opus-5-5"},
                     {"name": "bob", "kind": f"agent:tinkerer@{DEFAULT_MODEL}"},
                     {"name": "cy", "kind": "human"}]


def test_resume_without_a_setup_asks_for_seats(tmp_path: Path) -> None:
    game = tmp_path / "game"
    main(["code", "new", str(game), "--seat", "ada=passer", "--seat", "bob=passer", "--max-turns", "1"])
    (game / "seats.json").unlink()
    try:
        main(["code", "resume", str(game)])
    except SystemExit as e:
        assert "--seat" in str(e)
    else:
        raise AssertionError("resume without seats.json or --seat should stop")


def test_code_new_with_a_rules_file(tmp_path: Path) -> None:
    from metanomicon.common.paths import code_nomic_home
    rules = tmp_path / "my-rules.scm"
    rules.write_text((code_nomic_home() / "initial-rules.scm").read_text().replace(
        "The first player to reach 20 points wins", "The first player to reach 20 points (my rules) wins"))
    game = tmp_path / "game"
    main(["code", "new", str(game), "--seat", "ada=passer", "--seat", "bob=passer",
          "--max-turns", "1", "--rules", str(rules)])
    assert "(my rules)" in (game / "steps" / "000000.scm").read_text()
    assert load_setup(game)["rules"] == str(rules)
    # resume keeps the record of the rules the game started with
    main(["code", "resume", str(game)])
    assert load_setup(game)["rules"] == str(rules)
