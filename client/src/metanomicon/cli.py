"""Command line: start or resume a game with humans at the terminal.

  metanomicon new DIR --seat ada=agent:lawyer --seat bob=human --seat cy=passer
  metanomicon resume DIR --seat ada=agent:lawyer ...

Seat kinds: human (at this terminal), passer (always passes, stays silent,
votes no), supporter (always passes, votes yes), agent:CHARACTER (an AI
player with a character from characters/, on the Anthropic API; needs
ANTHROPIC_API_KEY in the environment or in .env at the project root).
"""

from __future__ import annotations

import argparse
import os
import sys

from .agents import DEFAULT_MODEL, AgentConfig, AgentSeat
from .host import Host, project_home
from .seats import HumanSeat, ScriptedSeat, Seat
from .table import play


def make_seat(name: str, kind: str, args: argparse.Namespace | None = None) -> Seat:
    if kind.startswith("agent:"):
        config = AgentConfig(character=kind.split(":", 1)[1],
                             model=getattr(args, "model", None) or DEFAULT_MODEL)
        if args is not None:
            config.max_tool_calls = args.tool_calls
            config.time_limit = args.time_limit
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
    raise SystemExit(f"unknown seat kind {kind!r} (human, passer, supporter, agent:CHARACTER)")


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
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model for agent seats")
    parser.add_argument("--tool-calls", type=int, default=12,
                        help="tool calls an agent may make per request")
    parser.add_argument("--time-limit", type=float, default=300.0,
                        help="seconds an agent may spend on one request")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="metanomicon", description="Play Metanomicon.")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="start a new game")
    new.add_argument("directory")
    new.add_argument("--seat", action="append", required=True,
                     help="NAME=KIND, in seat order; KIND is human, passer, supporter "
                          "or agent:CHARACTER")
    new.add_argument("--seed", type=int)
    new.add_argument("--max-turns", type=int)
    new.add_argument("--show-records", action="store_true")
    add_agent_options(new)

    resume = sub.add_parser("resume", help="resume a saved game")
    resume.add_argument("directory")
    resume.add_argument("--seat", action="append", required=True)
    resume.add_argument("--show-records", action="store_true")
    add_agent_options(resume)

    args = parser.parse_args(argv)
    seats = parse_seats(args.seat, args)
    if any(isinstance(s, AgentSeat) for s in seats.values()) and not anthropic_key_available():
        raise SystemExit("agent seats need ANTHROPIC_API_KEY, in the environment or in "
                         f"{project_home() / '.env'}")
    if len(seats) < 2:
        raise SystemExit("a game needs at least two seats")

    if args.command == "new":
        host = Host.new_game(args.directory, list(seats), seed=args.seed,
                             max_turns=args.max_turns)
    else:
        host = Host.resume_game(args.directory)
    try:
        result = play(host, seats, show_records=args.show_records)
    except KeyboardInterrupt:
        print("\nStopped. Resume with: metanomicon resume", args.directory, file=sys.stderr)
        result = None
    finally:
        host.close()
    if result is None:
        print("The game is saved and can be resumed.", file=sys.stderr)
