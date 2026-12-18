"""
Regular expressions as abstract syntax trees.

Typical use::

    from automata_extensions.regex import parse_regex
    r = parse_regex('(a|b)*abb')
    r.nullable(), r.derivative('a'), r.simplify()
    r.to_nfa()                          # Thompson
    r.to_dfa()                          # Brzozowski (derivatives)
    r.to_dfa(method='positions')        # followpos (Dragon book)
"""

from .ast import (
    EMPTY,
    EPS,
    Concat,
    EmptySet,
    Epsilon,
    Regex,
    Star,
    Symbol,
    Union,
    concat,
    reverse,
    star,
    symbol,
    union,
)
from .derivatives import brzozowski_dfa, derivative
from .parser import RegexSyntaxError, parse_regex
from .positions import PositionAnalysis
from .simplify import simplify
from .thompson import thompson

__all__ = [
    "EMPTY",
    "EPS",
    "Concat",
    "EmptySet",
    "Epsilon",
    "PositionAnalysis",
    "Regex",
    "RegexSyntaxError",
    "Star",
    "Symbol",
    "Union",
    "brzozowski_dfa",
    "concat",
    "reverse",
    "derivative",
    "parse_regex",
    "simplify",
    "star",
    "symbol",
    "thompson",
    "union",
]
