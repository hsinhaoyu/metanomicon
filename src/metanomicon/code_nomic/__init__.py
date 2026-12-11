"""Code Nomic: the rules are Scheme programs, run by the engine in code-nomic/.

Python's part is a client of the Scheme host: it seats players (humans,
scripts, AI agents) and answers the engine's requests.
"""

from .agents import AgentSeat
from .host import Host, HostError, scheme_string
from .seats import HumanSeat, ScriptedSeat, Seat
from .table import play

__all__ = ["AgentSeat", "Host", "HostError", "HumanSeat", "ScriptedSeat", "Seat", "play",
           "scheme_string"]
