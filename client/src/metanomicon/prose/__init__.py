"""Prose Nomic: Nomic with rules in English, run by a Clerk model.

A control experiment for Metanomicon: the same seats and characters, but
the rules are numbered paragraphs of English that a model reads and
carries out, instead of Scheme that a kernel runs.
"""

from .clerk import Clerk, ClerkConfig, ClerkStep
from .game import ProseGame, initial_rules
from .play import play
from .seats import HumanProseSeat, ProseAgentSeat, ProseSeat, ScriptedProseSeat

__all__ = ["Clerk", "ClerkConfig", "ClerkStep", "HumanProseSeat", "ProseAgentSeat", "ProseGame",
           "ProseSeat", "ScriptedProseSeat", "initial_rules", "play"]
