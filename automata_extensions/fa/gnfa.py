"""ExtendedGNFA: automata-lib's GNFA + the graph algorithms of the extension."""

from __future__ import annotations

from automata.fa.gnfa import GNFA

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """
    Generalised NFA (transitions labelled by regular expressions).

    The graph algorithms (traversals, accessibility, SCC, cycles, exports)
    work on it; the algorithms that read words letter by letter raise a
    clear ``TypeError``. ``to_regex()`` is automata-lib's state elimination.

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedDFA, ExtendedGNFA
    >>> d = ExtendedDFA.from_regex('ab*')
    >>> g = ExtendedGNFA.from_dfa(d)
    >>> g.to_regex()
    'ab*'
    """

    __slots__ = ()
