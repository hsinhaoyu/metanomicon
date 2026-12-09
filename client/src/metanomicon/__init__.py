"""Metanomicon client: seats players at a game run by the Scheme host."""

from .agents import AgentConfig, AgentSeat
from .cli import main
from .host import Host, scheme_string
from .seats import HumanSeat, ScriptedSeat, Seat
from .table import play

__all__ = ["AgentConfig", "AgentSeat", "Host", "HumanSeat", "ScriptedSeat", "Seat", "main", "play", "scheme_string"]
