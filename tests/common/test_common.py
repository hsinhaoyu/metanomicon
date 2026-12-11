"""The parts both games share: prompts and an agent's files."""

from __future__ import annotations

from pathlib import Path

import pytest

from metanomicon.common.memory import AgentFiles
from metanomicon.common.paths import code_nomic_home, prose_nomic_home
from metanomicon.common.prompts import characters, load_instructions


def test_each_game_seats_only_its_own_characters() -> None:
    assert "tinkerer" in characters(code_nomic_home() / "prompts")
    assert "tinkerer" not in characters(prose_nomic_home() / "prompts")
    with pytest.raises(ValueError, match="no character 'tinkerer' in prose-nomic"):
        load_instructions(prose_nomic_home() / "prompts", "tinkerer")


def test_instructions_are_the_guide_then_the_character() -> None:
    text = load_instructions(code_nomic_home() / "prompts", "lawyer",
                             {"max_tool_calls": "4", "bill_template": "(bill ...)"})
    assert text.startswith("You are a player in Code Nomic")
    assert "at most 4 tool calls" in text and "{max_tool_calls}" not in text
    assert "{bill_template}" not in text
    assert text.rstrip().endswith((code_nomic_home() / "prompts/characters/lawyer.md")
                                  .read_text().strip())


def test_agent_files(tmp_path: Path) -> None:
    files = AgentFiles(tmp_path, "ada")
    assert files.read_notebook() == "(empty)" and files.read_messages() == "(none)"
    files.add_note(3, "vote", "Bob owes me.")
    files.add_note(3, "vote", "   ")
    files.add_message(3, "from bob: deal?")
    files.log(event="test", turn=3)
    assert files.read_notebook() == "## turn 3, vote\nBob owes me.\n\n"
    assert files.read_messages() == "- turn 3: from bob: deal?\n"
    assert '"seat": "ada"' in (tmp_path / "agents" / "log.jsonl").read_text()
