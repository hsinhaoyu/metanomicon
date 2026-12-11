"""An agent's system prompt: its game's guide, then its character.

Each game keeps its own prompts, in GAME/prompts/: guide.md, and one file
per character in characters/. A game can seat only its own characters.
"""

from __future__ import annotations

from pathlib import Path


def characters(prompts: Path) -> list[str]:
    return sorted(p.stem for p in (prompts / "characters").glob("*.md"))


def load_instructions(prompts: Path, character: str, fills: dict[str, str] | None = None) -> str:
    """The guide, with each {NAME} in it replaced from fills, then the character."""
    path = prompts / "characters" / f"{character}.md"
    if not path.exists():
        raise ValueError(f"no character {character!r} in {prompts.parent.name} "
                         f"(known: {', '.join(characters(prompts))})")
    guide = (prompts / "guide.md").read_text(encoding="utf-8")
    for name, value in (fills or {}).items():
        guide = guide.replace("{" + name + "}", value)
    return guide.strip() + "\n\n" + path.read_text(encoding="utf-8").strip()
