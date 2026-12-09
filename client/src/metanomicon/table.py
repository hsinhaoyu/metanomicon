"""The table: routes the host's messages to the seats until the game ends."""

from __future__ import annotations

from collections.abc import Callable

from .host import Host
from .seats import Seat


def play(host: Host, seats: dict[str, Seat],
         output: Callable[[str], None] = print, show_records: bool = False) -> dict | None:
    """Runs the game. Returns the game_over message, or None if the host
    stopped without one (the game can then be resumed)."""
    while True:
        message = host.next_message()
        if message is None:
            return None
        kind = message.get("type")
        if kind == "hello":
            output(f"Game {message['game']}: seats {', '.join(message['seats'])}, "
                   f"turn {message['turn']}, step {message['step']}.")
        elif kind == "notify":
            to = message.get("seat", "all")
            if to == "all":
                output(message.get("text", ""))
            else:
                # Private to one seat. On a shared terminal everyone sees
                # it; agent seats also keep it for their own prompts.
                output(f"(private, to {to}) {message.get('text', '')}")
                if to in seats:
                    seats[to].receive_private(message.get("text", ""), message.get("turn"))
        elif kind == "record":
            if show_records:
                output(";; " + message.get("entry", ""))
        elif kind == "request":
            seat = seats.get(message["seat"])
            if seat is None:
                raise KeyError(f"no seat called {message['seat']}")
            host.reply(message["id"], seat.respond(message, host))
        elif kind == "crisis":
            output("!! Constitutional crisis: " + message.get("entry", ""))
            if message.get("fallback"):
                output("!! The engine falls back to the last rules that completed a turn.")
        elif kind == "game_over":
            winner = message.get("winner")
            if message.get("reason") == "won":
                output(f"Game over: {winner} wins. Scores: {message.get('scores')}")
            else:
                output(f"Game over ({message.get('reason')}). Scores: {message.get('scores')}")
            return message
        elif kind == "error":
            output("host: " + message.get("message", ""))
        else:
            output(f"host sent {message}")
