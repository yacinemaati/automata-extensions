"""
Extended finite automata.

    from automata_extensions.fa import ExtendedDFA, ExtendedNFA, ExtendedGNFA
"""

from .base import ExtendedFA
from .dfa import ExtendedDFA
from .gnfa import ExtendedGNFA
from .nfa import ExtendedNFA

__all__ = ["ExtendedFA", "ExtendedDFA", "ExtendedNFA", "ExtendedGNFA"]
