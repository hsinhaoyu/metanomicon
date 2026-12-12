"""Where the project's files are."""

from __future__ import annotations

import os
from pathlib import Path


def project_home() -> Path:
    """The repository root, where code-nomic/ and prose-nomic/ live."""
    env = os.environ.get("METANOMICON_HOME")
    if env:
        return Path(env).resolve()
    # src/metanomicon/common/paths.py -> repository root
    return Path(__file__).resolve().parents[3]


def code_nomic_home() -> Path:
    return project_home() / "code-nomic"


def prose_nomic_home() -> Path:
    return project_home() / "prose-nomic"


STANDARD_RULES = "standard"


def ruleset_path(home: Path, rules: str | None, default_file: str, suffix: str) -> Path:
    """The starting rules for a new game. rules is a name, looked up in the
    game's rulesets/ folder (NAME.suffix), or the path of a file; None or
    "standard" is the game's own initial rules file."""
    if rules is None or rules == STANDARD_RULES:
        return home / default_file
    named = home / "rulesets" / f"{rules}{suffix}"
    if "/" not in rules and not rules.endswith(suffix):
        if named.exists():
            return named
        available = sorted([STANDARD_RULES] + [p.stem for p in (home / "rulesets").glob(f"*{suffix}")])
        raise SystemExit(f"no ruleset called {rules!r} (available: {', '.join(available)})")
    path = Path(rules).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"no rules file {path}")
    return path
