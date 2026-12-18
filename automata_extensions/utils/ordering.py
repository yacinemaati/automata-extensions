"""
Small helpers shared by every module of the extension.

States of an automaton may be strings, integers, tuples (product
constructions) or frozensets (subset construction). Python cannot compare
these types with ``<``, so we sort them with a robust key: this makes every
algorithm deterministic (same output at each run), which matters for tests,
documentation and teaching.
"""

from __future__ import annotations

from typing import Any, Hashable, Iterable, List, Tuple

EPSILON = ""
"""Symbol used by automata-lib for epsilon transitions."""


def state_key(state: Any) -> Tuple[int, str]:
    """
    Sort key usable on heterogeneous states.

    Integers come first (numerically), then everything else by its string
    representation, so ``[2, 10, 'q0']`` sorts as ``[2, 10, 'q0']``.

    Complexity
    ----------
    O(len(str(state))).
    """
    if isinstance(state, bool):
        return (1, str(state))
    if isinstance(state, int):
        return (0, f"{state:020d}")
    if isinstance(state, frozenset):
        return (2, str(sorted(state, key=state_key)))
    return (1, str(state))


def sorted_states(states: Iterable[Hashable]) -> List[Any]:
    """
    Return the states sorted with :func:`state_key`.

    Complexity
    ----------
    O(n log n).

    Examples
    --------
    >>> sorted_states({'q2', 'q0', 'q1'})
    ['q0', 'q1', 'q2']
    """
    return sorted(states, key=state_key)


def fresh_state(existing: Iterable[Hashable], base: str = "q") -> str:
    """
    Return a state name of the form ``base``, ``base1``, ``base2``...
    that does not belong to ``existing``.

    Complexity
    ----------
    O(n).

    Examples
    --------
    >>> fresh_state({'sink', 'sink1'}, 'sink')
    'sink2'
    """
    taken = set(existing)
    if base not in taken:
        return base
    index = 1
    while f"{base}{index}" in taken:
        index += 1
    return f"{base}{index}"


def state_label(state: Any) -> str:
    """
    Human readable label of a state (frozensets as ``{a,b}``, tuples as
    ``(a,b)``), used by traces and exports.

    Examples
    --------
    >>> state_label(frozenset({'q1', 'q0'}))
    '{q0,q1}'
    >>> state_label(('p', 'q'))
    '(p,q)'
    """
    if isinstance(state, frozenset):
        if not state:
            return "∅"
        return "{" + ",".join(state_label(s) for s in sorted_states(state)) + "}"
    if isinstance(state, tuple):
        return "(" + ",".join(state_label(s) for s in state) + ")"
    return str(state)
