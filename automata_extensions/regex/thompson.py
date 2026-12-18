"""
Thompson's construction: regular expression → ε-NFA (item 51).

By induction on the tree, each sub-expression ``r`` gives a fragment with a
single entry ``i`` and a single exit ``f``:

* ``∅``  :  i   f            (no transition)
* ``ε``  :  i --ε--> f
* ``a``  :  i --a--> f
* ``r|s``:  i --ε--> i_r, i --ε--> i_s, f_r --ε--> f, f_s --ε--> f
* ``rs`` :  f_r --ε--> i_s           (entry i_r, exit f_s)
* ``r*`` :  i --ε--> i_r, i --ε--> f, f_r --ε--> i_r, f_r --ε--> f

The result has at most ``2|r|`` states and ``4|r|`` transitions, each state
having at most two outgoing epsilon transitions.
"""

from __future__ import annotations

from typing import Dict, Iterable, Set, Tuple

from ..utils.ordering import EPSILON
from .ast import Concat, EmptySet, Epsilon, Regex, Star, Symbol, Union
from .parser import parse_regex


def thompson(regex, input_symbols: Iterable[str] = ()):  # noqa: ANN001,ANN201
    """
    Build Thompson's ε-NFA of a regular expression.

    Parameters
    ----------
    regex : Regex or str
        The expression (a string is parsed first).
    input_symbols : iterable of str, optional
        Alphabet (default: letters of the expression).

    Returns
    -------
    ExtendedNFA
        States are the integers 0, 1, 2, ... (0 is the initial state).

    Complexity
    ----------
    O(|r|) states and transitions.

    Examples
    --------
    >>> n = thompson('a|b')
    >>> len(n.states), n.accepts('a'), n.accepts('ab')
    (6, True, False)
    """
    from ..fa.nfa import ExtendedNFA

    tree: Regex = parse_regex(regex)
    transitions: Dict[int, Dict[str, Set[int]]] = {}
    counter = [0]

    def new_state() -> int:
        q = counter[0]
        counter[0] += 1
        transitions[q] = {}
        return q

    def arc(p: int, a: str, q: int) -> None:
        transitions[p].setdefault(a, set()).add(q)

    def build(r: Regex) -> Tuple[int, int]:
        i = new_state()
        if isinstance(r, EmptySet):
            return i, new_state()
        if isinstance(r, Epsilon):
            f = new_state()
            arc(i, EPSILON, f)
            return i, f
        if isinstance(r, Symbol):
            f = new_state()
            arc(i, r.symbol, f)
            return i, f
        if isinstance(r, Union):
            exits = []
            for member in r.items:
                mi, mf = build(member)
                arc(i, EPSILON, mi)
                exits.append(mf)
            f = new_state()
            for mf in exits:
                arc(mf, EPSILON, f)
            return i, f
        if isinstance(r, Concat):
            previous = i
            for member in r.items:
                mi, mf = build(member)
                arc(previous, EPSILON, mi)
                previous = mf
            return i, previous
        if isinstance(r, Star):
            mi, mf = build(r.inner)
            f = new_state()
            arc(i, EPSILON, mi)
            arc(i, EPSILON, f)
            arc(mf, EPSILON, mi)
            arc(mf, EPSILON, f)
            return i, f
        raise TypeError(f"unknown node {r!r}")

    initial, final = build(tree)
    return ExtendedNFA(
        states=set(transitions),
        input_symbols=set(input_symbols) | set(tree.symbols()),
        transitions=transitions,
        initial_state=initial,
        final_states={final},
    )
