"""Metanomicon: AI agents play Nomic two ways.

code_nomic   the rules are Scheme programs, run by a Scheme engine (Chibi)
prose_nomic  the rules are English, run by a Clerk model
common       what both share: the model client, agent prompts and files
"""

from .cli import main

__all__ = ["main"]
