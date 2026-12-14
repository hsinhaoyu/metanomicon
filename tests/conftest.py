"""Tests never read the developer's own models.toml."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def no_models_file(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path_factory.mktemp("models") / "models.toml"
    monkeypatch.setenv("METANOMICON_MODELS", str(path))
    return path
