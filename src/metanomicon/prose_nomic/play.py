"""The Prose Nomic loop: the Clerk decides, the program carries it out."""

from __future__ import annotations

from collections.abc import Callable

from .clerk import Clerk
from .game import ProseGame
from .seats import ProseSeat, parse_message

# Answers to these kinds go on the public record as given.
PUBLIC_KINDS = {"action": "{seat} (action): {reply}",
                "debate": "{seat} speaks: {reply}",
                "vote": "{seat} votes: {reply}",
                "judgment": "{seat}, as Judge: {reply}",
                "reading": "{seat} reads the rules: {reply}"}


def play(game: ProseGame, clerk: Clerk, seats: dict[str, ProseSeat],
         output: Callable[[str], None] = print,
         max_steps_per_turn: int = 40, max_failures: int = 3) -> dict | None:
    """Runs the game until it ends. Returns a summary, or None if the
    Clerk kept failing (the game is saved and can be resumed)."""
    replies: list[dict] = []
    notes: list[str] = []
    if game.state["outstanding"]:
        asked = ", ".join(f"{r['seat']} ({r['kind']})" for r in game.state["outstanding"])
        notes.append(f"The game was resumed. These requests were never answered: {asked}. "
                     "Ask again whatever is still needed.")
        game.state["outstanding"] = []
    turn, steps_in_turn, failures = game.state["turn"], 0, 0
    output(f"Prose Nomic in {game.directory}: seats {', '.join(game.state['seats'])}, "
           f"turn {turn}.")

    while not game.state["game_over"]:
        step = clerk.step(game, replies, notes)
        if step is None:
            failures += 1
            if failures >= max_failures:
                output("!! The Clerk failed too often; stopping. The game can be resumed.")
                game.save()
                return None
            notes = ["Your last step could not be used and was dropped; the state is as before. "
                     "Return the step again."] + notes
            continue
        failures = 0
        skipped = game.apply(step)
        for entry in step.record:
            if entry.strip():
                output(entry.strip())
        notes = [f"This part of your last step could not be carried out: {p}" for p in skipped]
        replies = []
        requests = [] if game.state["game_over"] else [
            r for r in step.requests if r.seat in seats and r.text.strip()]
        game.state["outstanding"] = [r.model_dump() for r in requests]
        game.save()
        # The requests of one step are made at the same time (simultaneous
        # votes, one round of private messages), so every seat answers
        # before any answer is recorded or delivered. Otherwise a later
        # voter would read the earlier votes in the record, and a later
        # writer would already hold the earlier messages.
        answered = []
        for r in requests:
            request = {"seat": r.seat, "kind": r.kind, "text": r.text, "limit": r.limit,
                       "turn": game.state["turn"]}
            answered.append((request, seats[r.seat].respond(request, game)))
        for request, answer in answered:
            replies.append(carry_out(game, seats, request, answer, output))
        game.state["outstanding"] = []
        game.save_step(step.model_dump(), replies)

        if game.state["turn"] != turn:
            turn, steps_in_turn = game.state["turn"], 0
        else:
            steps_in_turn += 1
            if steps_in_turn >= max_steps_per_turn and not game.state["game_over"]:
                game.record(f"The Clerk did not finish turn {turn} in {max_steps_per_turn} steps; "
                            "the program ends the turn.")
                notes.append(f"Turn {turn} took {max_steps_per_turn} steps and was ended by the program.")
                game.end_turn()
                game.save()
                turn, steps_in_turn = game.state["turn"], 0

    s = game.state
    scores = ", ".join(f"{k} {v}" for k, v in s["scores"].items())
    if len(s["winners"]) == 1:
        output(f"Game over: {s['winners'][0]} wins. Scores: {scores}")
    elif s["winners"]:
        output(f"Game over: {' and '.join(s['winners'])} share the win. Scores: {scores}")
    else:
        output(f"Game over ({s['end_reason']}). Scores: {scores}")
    return {"winners": list(s["winners"]), "reason": s["end_reason"], "scores": dict(s["scores"]),
            "turn": s["turn"]}


def carry_out(game: ProseGame, seats: dict[str, ProseSeat], request: dict, answer: dict,
              output: Callable[[str], None]) -> dict:
    """Records or delivers one answer, and returns what the Clerk is told."""
    seat, kind = request["seat"], request["kind"]
    reply, dispute = answer.get("reply", "").strip(), answer.get("dispute", "").strip()
    told = reply
    if kind == "message":
        message = parse_message(reply, seat, game.state["seats"])
        if message is None:
            told = "(sent no message)"
        else:
            to, text = message
            limit = request.get("limit") or 500
            text = text[:limit]
            game.private(to, f"Private message from {seat}: {text}")
            seats[to].receive_private(f"Private message from {seat}: {text}", game.state["turn"])
            game.record(f"{seat} sent a private message to {to}.")
            output(f"{seat} sent a private message to {to}.")
            told = f"(sent a private message to {to})"
    elif kind in PUBLIC_KINDS:
        line = PUBLIC_KINDS[kind].format(seat=seat, reply=reply)
        game.record(line)
        output(line)
    if dispute:
        line = f"{seat} calls for judgment: {dispute}"
        game.record(line)
        output(line)
    return {"seat": seat, "kind": kind, "reply": told, "dispute": dispute}
