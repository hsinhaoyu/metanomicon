"""Naming models and providers: common/models.py, with no model API called."""

from __future__ import annotations

from pathlib import Path

import pytest

from metanomicon.common.llm import AgentConfig, is_account_error
from metanomicon.common.models import canonical, default_model, missing_setup, resolve

SETTINGS = """
[defaults]
model = "gpt"
clerk = "foundry/claude-opus-5-5"

[aliases]
gpt = "foundry/gpt-5.2"
fast = "gpt"

[providers.foundry]
project_endpoint = "https://res.services.ai.azure.com/api/projects/p"
resource = "res"

[providers.lab]
kind = "foundry"
"""


@pytest.fixture
def models_file(no_models_file: Path) -> Path:
    no_models_file.write_text(SETTINGS)
    return no_models_file


def test_names_without_a_models_file() -> None:
    assert canonical("claude-opus-5-5") == "anthropic/claude-opus-5-5"   # old games resume
    assert canonical("anthropic/claude-opus-5-5") == "anthropic/claude-opus-5-5"
    assert canonical("foundry/gpt-5.2") == "foundry/gpt-5.2"
    assert default_model() == "anthropic/claude-sonnet-5-5"
    assert default_model("clerk") == "anthropic/claude-opus-5-5"
    with pytest.raises(ValueError, match="names no provider"):
        resolve("gpt-5.2")
    with pytest.raises(ValueError, match="unknown provider 'openai'"):
        resolve("openai/gpt-5.2")


def test_aliases_defaults_and_providers_from_the_file(models_file: Path) -> None:
    assert canonical("fast") == "foundry/gpt-5.2"            # an alias of an alias
    assert default_model() == "gpt" and default_model("clerk") == "foundry/claude-opus-5-5"
    assert AgentConfig(character="lawyer").model == "gpt"
    lab = resolve("lab/llama-4")
    assert (lab.provider, lab.kind, lab.model) == ("lab", "foundry", "llama-4")
    assert resolve("gpt").settings["resource"] == "res"


def test_prompt_caching_only_where_the_provider_has_it(models_file: Path) -> None:
    assert AgentConfig(character="lawyer", model="claude-sonnet-5-5").caching()
    assert AgentConfig(character="lawyer", model="foundry/claude-opus-5-5").caching()
    assert not AgentConfig(character="lawyer", model="foundry/gpt-5.2").caching()
    assert not AgentConfig(character="lawyer", model="claude-sonnet-5-5", cache_prompts=False).caching()


def test_missing_setup_is_found_before_the_game(models_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("METANOMICON_HOME", str(models_file.parent))   # no .env there
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("FOUNDRY_PROJECT_ENDPOINT", raising=False)
    assert "ANTHROPIC_API_KEY" in missing_setup("anthropic/claude-opus-5-5")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    assert missing_setup("anthropic/claude-opus-5-5") is None
    assert missing_setup("gpt") is None
    assert missing_setup("foundry/claude-opus-5-5") is None
    assert "project_endpoint" in missing_setup("lab/llama-4")
    assert "names no provider" in missing_setup("llama-4")


def test_account_errors_from_any_provider() -> None:
    class StatusError(Exception):
        def __init__(self, status: int) -> None:
            super().__init__("request failed")
            self.status_code = status

    class CredentialUnavailableError(Exception):
        pass

    assert is_account_error(StatusError(401)) and is_account_error(StatusError(403))
    assert not is_account_error(StatusError(429)) and not is_account_error(StatusError(500))
    assert is_account_error(RuntimeError("Error code: 429 - insufficient_quota"))
    assert is_account_error(CredentialUnavailableError("Please run 'az login'"))
    try:
        try:
            raise StatusError(402)
        except StatusError as e:
            raise RuntimeError("the request failed") from e
    except RuntimeError as wrapped:
        assert is_account_error(wrapped)
