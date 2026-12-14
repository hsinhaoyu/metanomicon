"""Which model a seat or the Clerk talks to, and through which provider.

A model is named PROVIDER/MODEL: anthropic/claude-opus-5-5, foundry/gpt-5.2,
foundry/claude-opus-5-5. A bare claude-... name means anthropic/claude-...,
so games saved before providers existed still resume. Any name may also be
an alias from models.toml.

models.toml, at the repository root and gitignored, holds what differs from
one person to the next: each provider's endpoint and sign-in, short names for
models, and the default models. models.example.toml shows the format. With
no models.toml, the built-in providers read their settings from the
environment or .env.

A provider has a kind, which says which Agent Framework client talks to it.
To support another service, add a ProviderKind subclass to KINDS.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from importlib.util import find_spec
from pathlib import Path
from typing import Any

from .paths import project_home

MODELS_FILE = "models.toml"
BUILTIN_DEFAULTS = {"model": "anthropic/claude-sonnet-5-5", "clerk": "anthropic/claude-opus-5-5"}


# -- settings ------------------------------------------------------------------

def models_file() -> Path:
    """models.toml at the repository root, or the file METANOMICON_MODELS names."""
    env = os.environ.get("METANOMICON_MODELS")
    return Path(env).expanduser() if env else project_home() / MODELS_FILE


def load_settings() -> dict[str, Any]:
    path = models_file()
    if not path.exists():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"{path}: {e}") from e


def env_file() -> Path | None:
    path = project_home() / ".env"
    return path if path.exists() else None


def env_value(name: str) -> str | None:
    """A variable from the environment, else from .env at the repository root."""
    if os.environ.get(name):
        return os.environ[name]
    path = env_file()
    if path is None:
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key.strip() == name and value.strip():
            return value.strip().strip("\"'")
    return None


def default_model(role: str = "model") -> str:
    """The model agent seats ("model") or the Clerk ("clerk") use when none is given."""
    return load_settings().get("defaults", {}).get(role) or BUILTIN_DEFAULTS[role]


# -- choosing a model ------------------------------------------------------------

@dataclass(frozen=True)
class ModelChoice:
    provider: str                    # the provider's name, as in models.toml
    kind: str                        # which client: a key of KINDS
    model: str                       # the model's name at that provider
    settings: dict[str, Any] = field(default_factory=dict, compare=False)

    def __str__(self) -> str:
        return f"{self.provider}/{self.model}"

    @property
    def handler(self) -> ProviderKind:
        return KINDS[self.kind]

    @property
    def caching(self) -> bool:
        """Whether requests should mark the prompt for caching (Claude's prompt caching)."""
        return self.handler.caching(self)


def providers(settings: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """Every provider by name: the built-in ones, then those models.toml adds or changes."""
    settings = load_settings() if settings is None else settings
    out: dict[str, dict[str, Any]] = {name: {"kind": name} for name in KINDS}
    for name, entry in settings.get("providers", {}).items():
        out[name] = {**out.get(name, {}), **entry}
        out[name].setdefault("kind", name)
    return out


def resolve(spec: str, settings: dict[str, Any] | None = None) -> ModelChoice:
    """The model a name stands for: an alias, PROVIDER/MODEL, or a bare claude-... name."""
    settings = load_settings() if settings is None else settings
    aliases = settings.get("aliases", {})
    seen = [spec]
    while spec in aliases:
        spec = aliases[spec]
        if spec in seen:
            raise ValueError(f"alias loop in {models_file()}: {' -> '.join(seen + [spec])}")
        seen.append(spec)
    known = providers(settings)
    if "/" in spec:
        provider, model = spec.split("/", 1)
    elif spec.startswith("claude-"):
        provider, model = "anthropic", spec
    else:
        hint = f" or an alias in {models_file()}" if aliases or models_file().exists() else ""
        raise ValueError(f"model {spec!r} names no provider: write PROVIDER/MODEL{hint} "
                         f"(providers: {', '.join(sorted(known))})")
    if provider not in known:
        raise ValueError(f"unknown provider {provider!r} in {spec!r} "
                         f"(providers: {', '.join(sorted(known))}; add others in {models_file()})")
    entry = known[provider]
    if entry["kind"] not in KINDS:
        raise ValueError(f"provider {provider!r} has unknown kind {entry['kind']!r} "
                         f"(kinds: {', '.join(sorted(KINDS))})")
    if not model:
        raise ValueError(f"no model named in {spec!r}")
    return ModelChoice(provider, entry["kind"], model, entry)


def canonical(spec: str) -> str:
    """The name to save in a game's setup: PROVIDER/MODEL, aliases spelled out."""
    return str(resolve(spec))


def missing_setup(spec: str) -> str | None:
    """What is missing before this model can take requests, or None. Checked
    before a game starts, so it stops at once rather than on the first request."""
    try:
        choice = resolve(spec)
    except ValueError as e:
        return str(e)
    return choice.handler.missing(choice)


# -- provider kinds -----------------------------------------------------------------

class ProviderKind:
    """How to talk to one kind of service."""

    def client(self, choice: ModelChoice, limits: dict[str, Any]) -> Any:
        """An Agent Framework chat client; limits is its function_invocation_configuration."""
        raise NotImplementedError

    def caching(self, choice: ModelChoice) -> bool:
        return False

    def missing(self, choice: ModelChoice) -> str | None:
        return None


class Anthropic(ProviderKind):
    """Claude on the Anthropic API. Key: ANTHROPIC_API_KEY."""

    def client(self, choice: ModelChoice, limits: dict[str, Any]) -> Any:
        from agent_framework.anthropic import AnthropicClient

        path = env_file()
        return AnthropicClient(model=choice.model, function_invocation_configuration=limits,
                               env_file_path=str(path) if path else None)

    def caching(self, choice: ModelChoice) -> bool:
        return True

    def missing(self, choice: ModelChoice) -> str | None:
        if env_value("ANTHROPIC_API_KEY"):
            return None
        return (f"{choice} needs ANTHROPIC_API_KEY, in the environment or in "
                f"{project_home() / '.env'}")


class Foundry(ProviderKind):
    """Microsoft Foundry. Claude models go through Foundry's Anthropic API
    (AnthropicFoundryClient), so prompt caching still works; every other
    model goes through the project's OpenAI Responses API (FoundryChatClient).

    Settings, in models.toml or the environment:
      project_endpoint   (FOUNDRY_PROJECT_ENDPOINT)   for non-Claude models
      resource           (ANTHROPIC_FOUNDRY_RESOURCE) for Claude models, or
      anthropic_base_url (ANTHROPIC_FOUNDRY_BASE_URL)
      auth = "cli" (the default: az login) or "default" (DefaultAzureCredential)
    Claude models use ANTHROPIC_FOUNDRY_API_KEY if it is set, else Azure sign-in.
    """

    AZURE_SCOPE = "https://ai.azure.com/.default"

    @staticmethod
    def is_claude(choice: ModelChoice) -> bool:
        return choice.model.startswith("claude-")

    def credential(self, choice: ModelChoice) -> Any:
        from azure.identity.aio import AzureCliCredential, DefaultAzureCredential

        auth = choice.settings.get("auth", "cli")
        if auth == "cli":
            return AzureCliCredential()
        if auth == "default":
            return DefaultAzureCredential()
        raise ValueError(f"provider {choice.provider!r}: auth must be \"cli\" or \"default\", not {auth!r}")

    def client(self, choice: ModelChoice, limits: dict[str, Any]) -> Any:
        path = env_file()
        env_path = str(path) if path else None
        if self.is_claude(choice):
            from agent_framework.foundry import AnthropicFoundryClient

            token = None
            if not env_value("ANTHROPIC_FOUNDRY_API_KEY"):
                from azure.identity.aio import get_bearer_token_provider

                token = get_bearer_token_provider(self.credential(choice), self.AZURE_SCOPE)
            return AnthropicFoundryClient(
                model=choice.model, resource=choice.settings.get("resource"),
                base_url=choice.settings.get("anthropic_base_url"),
                azure_ad_token_provider=token, function_invocation_configuration=limits,
                env_file_path=env_path)
        from agent_framework.foundry import FoundryChatClient

        return FoundryChatClient(
            project_endpoint=choice.settings.get("project_endpoint"), model=choice.model,
            credential=self.credential(choice), function_invocation_configuration=limits,
            env_file_path=env_path)

    def caching(self, choice: ModelChoice) -> bool:
        return self.is_claude(choice)

    def missing(self, choice: ModelChoice) -> str | None:
        where = f"[providers.{choice.provider}] in {models_file()}"
        if self.is_claude(choice):
            if choice.settings.get("resource") or choice.settings.get("anthropic_base_url") \
                    or env_value("ANTHROPIC_FOUNDRY_RESOURCE") or env_value("ANTHROPIC_FOUNDRY_BASE_URL"):
                return None
            return f"{choice} needs a resource (or anthropic_base_url) in {where}"
        if find_spec("agent_framework_foundry") is None:
            return f"{choice} needs the Foundry client: uv sync --extra foundry"
        if choice.settings.get("project_endpoint") or env_value("FOUNDRY_PROJECT_ENDPOINT"):
            return None
        return f"{choice} needs a project_endpoint in {where}"


KINDS: dict[str, ProviderKind] = {
    "anthropic": Anthropic(),
    "foundry": Foundry(),
}
