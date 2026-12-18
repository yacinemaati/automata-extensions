"""
Brzozowski derivatives and the Brzozowski automaton (items 49 and 50).

The derivative of a language ``L`` by a letter ``a`` is
``a⁻¹L = {w : aw ∈ L}``. Brzozowski (1964) showed that it can be computed
*symbolically* on regular expressions, and that an expression has finitely
many derivatives up to associativity, commutativity and idempotence of the
union (guaranteed here by the smart constructors). The derivatives are
therefore the states of a DFA:

* initial state: ``r``;
* transition: ``s --a--> a⁻¹s``;
* final states: the nullable derivatives.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Iterable

from .ast import EMPTY, EPS, Concat, EmptySet, Epsilon, Regex, Star, Symbol, Union
from .ast import concat, union


def derivative(r: Regex, a: str) -> Regex:
    """
    Brzozowski derivative of ``r`` by the letter ``a``.

    Complexity
    ----------
    O(|r|) nodes created.

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> str(derivative(parse_regex('ab*|b'), 'a'))
    'b*'
    """
    if isinstance(r, (EmptySet, Epsilon)):
        return EMPTY
    if isinstance(r, Symbol):
        return EPS if r.symbol == a else EMPTY
    if isinstance(r, Union):
        return union(*(derivative(m, a) for m in r.items))
    if isinstance(r, Star):
        return concat(derivative(r.inner, a), r)
    if isinstance(r, Concat):
        head, tail = r.items[0], concat(*r.items[1:])
        first = concat(derivative(head, a), tail)
        if head.nullable():
            return union(first, derivative(tail, a))
        return first
    raise TypeError(f"unknown node {r!r}")


def brzozowski_dfa(r: Regex, input_symbols: Iterable[str] = ()):  # noqa: ANN201
    """
    DFA whose states are the (simplified) derivatives of ``r``.

    State names are the derivatives written in textbook notation, so the
    automaton documents itself: the state ``'b*'`` recognises ``b*``.

    Parameters
    ----------
    r : Regex
        The expression.
    input_symbols : iterable of str, optional
        Alphabet (default: letters of ``r``).

    Returns
    -------
    ExtendedDFA
        A complete DFA (the derivative ``∅`` is the sink state).

    Complexity
    ----------
    O(n · |Σ| · |r|) where n is the number of distinct derivatives
    (n can be exponential in |r| in the worst case).

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> dfa = brzozowski_dfa(parse_regex('(ab)*'))
    >>> sorted(dfa.states), dfa.accepts('abab')
    (['(ab)*', 'b(ab)*', '∅'], True)
    """
    from ..fa.dfa import ExtendedDFA

    alphabet = sorted(set(input_symbols) | set(r.symbols()))
    start = r.simplify()
    names: Dict[Regex, str] = {}

    def name(s: Regex) -> str:
        if s not in names:
            names[s] = s.pretty()
        return names[s]

    transitions: Dict[str, Dict[str, str]] = {}
    finals = set()
    queue = deque([start])
    seen = {start}
    while queue:
        s = queue.popleft()
        transitions[name(s)] = {}
        if s.nullable():
            finals.add(name(s))
        for a in alphabet:
            t = derivative(s, a).simplify()
            transitions[name(s)][a] = name(t)
            if t not in seen:
                seen.add(t)
                queue.append(t)
    return ExtendedDFA(
        states=set(transitions),
        input_symbols=set(alphabet),
        transitions=transitions,
        initial_state=name(start),
        final_states=finals,
    )
