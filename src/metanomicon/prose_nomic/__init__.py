"""Prose Nomic: Nomic with rules in English, run by a Clerk model.

The counterpart of Code Nomic: the same kind of seats, but the rules are
numbered paragraphs of English that a model reads and carries out,
instead of Scheme that a kernel runs.
"""

from .clerk import Clerk, ClerkConfig, ClerkStep
from .game import ProseGame, initial_rules, with_target
from .play import play
from .seats import HumanProseSeat, ProseAgentSeat, ProseSeat, ScriptedProseSeat

__all__ = ["Clerk", "ClerkConfig", "ClerkStep", "HumanProseSeat", "ProseAgentSeat", "ProseGame",
           "ProseSeat", "ScriptedProseSeat", "initial_rules", "play", "with_target"]
