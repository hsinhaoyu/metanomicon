"""The parts both games share: prompts and an agent's files."""

from __future__ import annotations

from pathlib import Path

import pytest

from metanomicon.common.memory import AgentFiles
from metanomicon.common.paths import code_nomic_home, prose_nomic_home, ruleset_path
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


def test_a_declined_answer_is_asked_again_without_tools() -> None:
    import asyncio

    from agent_framework import tool
    from pydantic import BaseModel, ConfigDict

    from fake_model import REFUSE, FakeClient
    from metanomicon.common.llm import run_structured

    class Answer(BaseModel):
        model_config = ConfigDict(extra="forbid")
        reply: str

    @tool(name="read_record")
    async def read_record(turn: int) -> str:
        """A turn of the record."""
        return ""

    events: list[tuple[str, dict]] = []
    client = FakeClient([REFUSE, {"reply": "yes"}], [])
    answer = asyncio.run(run_structured(client, "Play.", "Vote.", Answer, name="ada",
                                        tools=[read_record], cache=False,
                                        log=lambda event, **f: events.append((event, f))))
    assert answer is not None and answer.reply == "yes"
    assert client.tools_offered == [["read_record"], []]
    answers = [f for e, f in events if e == "answer"]
    assert answers[0]["finish"] == "content_filter"
    assert answers[0]["problem"] == "the model declined to answer"
    assert client.seen[1][-1].text == "Vote."      # the retry is the prompt itself, afresh
    assert len(client.seen[1]) == 2                # system and prompt only: a new session


def test_ruleset_path(tmp_path: Path) -> None:
    home = prose_nomic_home()
    assert ruleset_path(home, None, "initial-rules.md", ".md") == home / "initial-rules.md"
    assert ruleset_path(home, "standard", "initial-rules.md", ".md") == home / "initial-rules.md"
    assert ruleset_path(home, "suber", "initial-rules.md", ".md") == home / "rulesets" / "suber.md"
    mine = tmp_path / "mine.md"
    mine.write_text("101. Be kind.\n")
    assert ruleset_path(home, str(mine), "initial-rules.md", ".md") == mine
    with pytest.raises(SystemExit, match="available: standard, suber"):
        ruleset_path(home, "nosuch", "initial-rules.md", ".md")
    with pytest.raises(SystemExit, match="no rules file"):
        ruleset_path(home, str(tmp_path / "missing.md"), "initial-rules.md", ".md")


def test_run_request_closes_the_client_on_its_own_loop():
    """A client left open is closed by the garbage collector after its event
    loop has gone, which prints "Event loop is closed" tracebacks."""
    import asyncio

    from metanomicon.common.llm import run_request

    class Client:
        loop = closed_on = None

        async def close(self):
            self.closed_on = asyncio.get_running_loop()

    async def work(client):
        client.loop = asyncio.get_running_loop()
        return "answer"

    client = Client()
    assert run_request(client, work, timeout=5) == "answer"
    assert client.closed_on is client.loop is not None

    async def fail(client):
        raise ValueError("no")

    client = Client()
    with pytest.raises(ValueError):
        run_request(client, fail, timeout=5)
    assert client.closed_on is not None
