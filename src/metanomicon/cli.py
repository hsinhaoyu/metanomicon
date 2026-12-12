"""Command line: start or resume a game of Code Nomic or Prose Nomic.

  metanomicon code new DIR --seat ada=agent:lawyer --seat bob=human --seat cy=passer
  metanomicon code resume DIR     (the seats and options the game was saved with)
  metanomicon code resume DIR --seat ada=agent:lawyer ...   (or new ones)
  metanomicon prose new DIR --seat ada=agent:lawyer ...
  metanomicon prose resume DIR

Code Nomic's rules are Scheme programs run by its engine; Prose Nomic's
are English, run by a Clerk model.

Seat kinds: human (at this terminal), passer (always passes, stays silent,
votes no), supporter (always passes, votes yes), agent:CHARACTER (an AI
player with a character from the game's prompts/characters/, on the
Anthropic API; needs
ANTHROPIC_API_KEY in the environment or in .env at the project root).
agent:CHARACTER@MODEL gives one seat its own model, e.g.
agent:lawyer@claude-opus-5-5; other agent seats use --model.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .code_nomic.agents import AgentSeat
from .code_nomic.host import Host
from .code_nomic.seats import HumanSeat, ScriptedSeat, Seat
from .code_nomic.table import play
from .common.llm import DEFAULT_MODEL, AgentConfig, ServiceUnavailable
from .common.paths import code_nomic_home, project_home, prose_nomic_home, ruleset_path

if TYPE_CHECKING:
    from .prose_nomic import ProseSeat


SETUP_FILE = "seats.json"
OPTION_DEFAULTS: dict[str, Any] = {"model": DEFAULT_MODEL, "max_tokens": 8_000,
                                   "tool_calls": 12, "time_limit": 300.0}


def resolve_options(args: argparse.Namespace, saved: dict[str, Any] | None = None) -> None:
    """Fill agent options left unset on the command line: from the game's
    saved setup when resuming, else from the defaults."""
    saved = saved or {}
    for key, default in OPTION_DEFAULTS.items():
        if getattr(args, key, None) is None:
            setattr(args, key, saved.get(key, default))


def seat_specs(specs: list[str], args: argparse.Namespace) -> list[dict[str, str]]:
    """NAME=KIND specs as records, with every agent seat's model spelled out."""
    out = []
    for spec in specs:
        name, _, kind = spec.partition("=")
        kind = kind or "human"
        if kind.startswith("agent:"):
            character, model = agent_spec(kind, args)
            kind = f"agent:{character}@{model}"
        out.append({"name": name, "kind": kind})
    return out


def save_setup(directory: str | Path, specs: list[str], args: argparse.Namespace) -> None:
    """Record who sits where, as what, on which model, in the game folder,
    so the game can be resumed and read later without the command line."""
    setup = {"seats": seat_specs(specs, args),
             "options": {key: getattr(args, key) for key in OPTION_DEFAULTS}}
    # the starting rules are chosen once, by new; resume keeps what was saved
    rules = getattr(args, "rules", None) or (load_setup(directory) or {}).get("rules")
    if rules:
        setup["rules"] = rules
    # the host may not have made the folder yet; it accepts one that exists
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / SETUP_FILE).write_text(json.dumps(setup, indent=2) + "\n", encoding="utf-8")


def load_setup(directory: str | Path) -> dict[str, Any] | None:
    path = Path(directory) / SETUP_FILE
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def resume_specs(args: argparse.Namespace) -> list[str]:
    """The seats for a resumed game: --seat if given, else the saved setup.
    Agent options not given on the command line come from the saved setup."""
    setup = load_setup(args.directory)
    resolve_options(args, setup["options"] if setup else None)
    if args.seat:
        return args.seat
    if setup is None:
        raise SystemExit(f"no {SETUP_FILE} in {args.directory}: give the seats with --seat")
    return [f"{s['name']}={s['kind']}" for s in setup["seats"]]


def agent_spec(kind: str, args: argparse.Namespace | None) -> tuple[str, str]:
    """agent:CHARACTER or agent:CHARACTER@MODEL, as (character, model).
    Without @MODEL the seat uses --model."""
    character, _, model = kind.split(":", 1)[1].partition("@")
    if not character:
        raise SystemExit(f"no character in seat kind {kind!r}")
    return character, model or getattr(args, "model", None) or DEFAULT_MODEL


def make_seat(name: str, kind: str, args: argparse.Namespace | None = None) -> Seat:
    if kind.startswith("agent:"):
        character, model = agent_spec(kind, args)
        config = AgentConfig(character=character, model=model)
        if args is not None:
            config.max_tool_calls = args.tool_calls
            config.time_limit = args.time_limit
            config.max_tokens = args.max_tokens
        try:
            return AgentSeat(name, config)
        except ValueError as e:
            raise SystemExit(str(e))
    if kind == "human":
        return HumanSeat(name)
    if kind == "passer":
        return ScriptedSeat(name)
    if kind == "supporter":
        return ScriptedSeat(name, {"vote": lambda request: "yes"})
    raise SystemExit(f"unknown seat kind {kind!r} (human, passer, supporter, agent:CHARACTER[@MODEL])")


def parse_seats(specs: list[str], args: argparse.Namespace | None = None) -> dict[str, Seat]:
    seats: dict[str, Seat] = {}
    for spec in specs:
        name, _, kind = spec.partition("=")
        seats[name] = make_seat(name, kind or "human", args)
    return seats


def anthropic_key_available() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    env = project_home() / ".env"
    return env.exists() and any(line.strip().startswith("ANTHROPIC_API_KEY=")
                                for line in env.read_text(encoding="utf-8").splitlines())


def add_agent_options(parser: argparse.ArgumentParser) -> None:
    # Defaults are None so that resume can tell an option given on the
    # command line from one to take from the game's saved setup.
    parser.add_argument("--model", help=f"model for agent seats (default {DEFAULT_MODEL})")
    parser.add_argument("--max-tokens", type=int,
                        help="longest answer an agent may write, in tokens (default 8000)")
    parser.add_argument("--tool-calls", type=int,
                        help="tool calls an agent may make per request (default 12)")
    parser.add_argument("--time-limit", type=float,
                        help="seconds an agent may spend on one request (default 300)")


def make_prose_seat(name: str, kind: str, args: argparse.Namespace) -> "ProseSeat":
    from .prose_nomic import HumanProseSeat, ProseAgentSeat, ScriptedProseSeat

    if kind.startswith("agent:"):
        character, model = agent_spec(kind, args)
        config = AgentConfig(character=character, model=model, max_tokens=args.max_tokens,
                             max_tool_calls=args.tool_calls, time_limit=args.time_limit)
        try:
            return ProseAgentSeat(name, config)
        except ValueError as e:
            raise SystemExit(str(e))
    if kind == "human":
        return HumanProseSeat(name)
    if kind == "passer":
        return ScriptedProseSeat(name)
    if kind == "supporter":
        return ScriptedProseSeat(name, {"vote": lambda request: "for"})
    raise SystemExit(f"unknown seat kind {kind!r} (human, passer, supporter, agent:CHARACTER[@MODEL])")


def stopped_by_api(error: ServiceUnavailable, game: str, directory: str) -> None:
    """The model API refused every request (credit, key or permission): the
    request waiting for an answer stays open, to be asked again on resume."""
    print(f"\nStopped: the model API refused the request ({error}).\n"
          "Check the account's credit and API key, then resume with: "
          f"metanomicon {game} resume {directory}", file=sys.stderr)


def prose_main(args: argparse.Namespace) -> None:
    from .prose_nomic import Clerk, ClerkConfig, ProseGame, initial_rules, play as play_prose, with_target

    if args.action == "new":
        resolve_options(args)
        specs = args.seat
    else:
        specs = resume_specs(args)
    seats = {}
    for spec in specs:
        name, _, kind = spec.partition("=")
        seats[name] = make_prose_seat(name, kind or "human", args)
    if len(seats) < 2:
        raise SystemExit("a game needs at least two seats")
    if not anthropic_key_available():
        raise SystemExit("the Clerk needs ANTHROPIC_API_KEY, in the environment or in "
                         f"{project_home() / '.env'}")
    if args.action == "new":
        rules_file = ruleset_path(prose_nomic_home(), args.rules, "initial-rules.md", ".md")
        try:
            rules = initial_rules(rules_file)
        except ValueError as e:
            raise SystemExit(str(e))
        if args.target is not None:
            if args.target < 1:
                raise SystemExit("--target must be at least 1")
            try:
                rules = with_target(rules, args.target)
            except ValueError as e:
                raise SystemExit(str(e))
        game = ProseGame.new(args.directory, list(seats), max_turns=args.max_turns, rules=rules)
    else:
        game = ProseGame.load(args.directory)
        if list(seats) != game.state["seats"]:
            raise SystemExit(f"this game's seats are {', '.join(game.state['seats'])}")
    save_setup(args.directory, specs, args)
    clerk = Clerk(ClerkConfig(model=args.clerk_model))
    try:
        result = play_prose(game, clerk, seats)
    except KeyboardInterrupt:
        print("\nStopped. Resume with: metanomicon prose resume", args.directory, file=sys.stderr)
        result = None
    except ServiceUnavailable as e:
        stopped_by_api(e, "prose", args.directory)
        result = None
    if result is None:
        print("The game is saved and can be resumed.", file=sys.stderr)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="metanomicon",
                                     description="Play Code Nomic or Prose Nomic.")
    sub = parser.add_subparsers(dest="command", required=True)
    seat_help = "NAME=KIND, in seat order; KIND is human, passer, supporter or agent:CHARACTER[@MODEL]"
    resume_help = "; default: the seats the game was saved with"
    rules_help = ("starting rules: standard (the default), the name of a file in the game's "
                  "rulesets/ folder, or the path of a rules file")

    code = sub.add_parser("code", help="Code Nomic: rules are Scheme programs, run by the engine")
    code_sub = code.add_subparsers(dest="action", required=True)
    new = code_sub.add_parser("new", help="start a new Code Nomic game")
    new.add_argument("directory")
    new.add_argument("--seat", action="append", required=True, help=seat_help)
    new.add_argument("--seed", type=int)
    new.add_argument("--max-turns", type=int)
    new.add_argument("--no-messages", action="store_true",
                     help="no private messages: starts the game with message-length 0")
    new.add_argument("--show-records", action="store_true")
    new.add_argument("--rules", help=rules_help)
    add_agent_options(new)
    resume = code_sub.add_parser("resume", help="resume a saved Code Nomic game")
    resume.add_argument("directory")
    resume.add_argument("--seat", action="append", help=seat_help + resume_help)
    resume.add_argument("--show-records", action="store_true")
    add_agent_options(resume)

    prose = sub.add_parser("prose", help="Prose Nomic: rules are English, run by a Clerk model")
    prose_sub = prose.add_subparsers(dest="action", required=True)
    for action in ("new", "resume"):
        p = prose_sub.add_parser(action, help=f"{'start a new' if action == 'new' else 'resume a saved'} "
                                              "Prose Nomic game")
        p.add_argument("directory")
        p.add_argument("--seat", action="append", required=action == "new",
                       help=seat_help + ("" if action == "new" else resume_help))
        if action == "new":
            p.add_argument("--max-turns", type=int)
            p.add_argument("--target", type=int,
                           help="points to win, written into rule 207 (default: the rules' 20)")
            p.add_argument("--rules", help=rules_help)
        p.add_argument("--clerk-model", default="claude-opus-5-5", help="model for the Clerk")
        add_agent_options(p)

    args = parser.parse_args(argv)
    if args.command == "prose":
        prose_main(args)
    else:
        code_main(args)


def code_main(args: argparse.Namespace) -> None:
    if args.action == "new":
        resolve_options(args)
        specs = args.seat
    else:
        specs = resume_specs(args)
    seats = parse_seats(specs, args)
    if any(isinstance(s, AgentSeat) for s in seats.values()) and not anthropic_key_available():
        raise SystemExit("agent seats need ANTHROPIC_API_KEY, in the environment or in "
                         f"{project_home() / '.env'}")
    if len(seats) < 2:
        raise SystemExit("a game needs at least two seats")

    if args.action == "new":
        rules_file = ruleset_path(code_nomic_home(), args.rules, "initial-rules.scm", ".scm")
        host = Host.new_game(args.directory, list(seats), seed=args.seed, rules=rules_file,
                             max_turns=args.max_turns,
                             message_length=0 if args.no_messages else None)
    else:
        host = Host.resume_game(args.directory)
    save_setup(args.directory, specs, args)
    try:
        result = play(host, seats, show_records=args.show_records)
    except KeyboardInterrupt:
        print("\nStopped. Resume with: metanomicon code resume", args.directory, file=sys.stderr)
        result = None
    except ServiceUnavailable as e:
        stopped_by_api(e, "code", args.directory)
        result = None
    finally:
        host.close()
    if result is None:
        print("The game is saved and can be resumed.", file=sys.stderr)
