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
