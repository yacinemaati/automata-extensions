"""
Position analysis of a regular expression (Glushkov; Aho, Sethi, Ullman).

Each occurrence of a letter is numbered from left to right (its *position*):
in ``(a|b)*abb`` the positions are 1:a 2:b 3:a 4:b 5:b. Then:

* ``nullable``  : ε ∈ L(r);
* ``firstpos``  : positions that can match the first letter of a word;
* ``lastpos``   : positions that can match the last letter;
* ``followpos(i)``: positions that can immediately follow position ``i``.

Two automata follow directly, without any epsilon transition:

* the **Glushkov automaton** (an NFA with one state per position + 1);
* the **direct DFA** of the Dragon book (states = sets of positions,
  built from ``followpos`` on the expression augmented with an end marker).
"""

from __future__ import annotations

from collections import deque
from typing import Dict, FrozenSet, Iterable, Set, Tuple

from .ast import Concat, EmptySet, Epsilon, Regex, Star, Symbol, Union

_Info = Tuple[bool, FrozenSet[int], FrozenSet[int]]  # nullable, first, last


class PositionAnalysis:
    """
    Results of the position analysis of an expression.

    Attributes
    ----------
    regex : Regex
        The analysed expression.
    symbol_at : dict[int, str]
        Letter at each position (positions start at 1).
    nullable : bool
    firstpos, lastpos : frozenset[int]
    followpos : dict[int, frozenset[int]]

    Complexity
    ----------
    O(|r|²) in the worst case (sizes of the followpos sets).

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> p = parse_regex('(a|b)*abb').positions()
    >>> sorted(p.firstpos), sorted(p.lastpos), p.followpos[1]
    ([1, 2, 3], [5], frozenset({1, 2, 3}))
    """

    def __init__(self, regex: Regex) -> None:
        self.regex = regex
        self.symbol_at: Dict[int, str] = {}
        self._follow: Dict[int, Set[int]] = {}
        self._counter = 0
        nullable, first, last = self._analyse(regex)
        self.nullable = nullable
        self.firstpos = first
        self.lastpos = last
        self.followpos: Dict[int, FrozenSet[int]] = {
            i: frozenset(self._follow.get(i, set())) for i in self.symbol_at
        }

    def _analyse(self, r: Regex) -> _Info:
        """Post-order traversal computing (nullable, first, last)."""
        if isinstance(r, EmptySet):
            return False, frozenset(), frozenset()
        if isinstance(r, Epsilon):
            return True, frozenset(), frozenset()
        if isinstance(r, Symbol):
            self._counter += 1
            i = self._counter
            self.symbol_at[i] = r.symbol
            return False, frozenset({i}), frozenset({i})
        if isinstance(r, Union):
            infos = [self._analyse(m) for m in r.items]
            return (
                any(n for n, _, _ in infos),
                frozenset().union(*(f for _, f, _ in infos)),
                frozenset().union(*(lst for _, _, lst in infos)),
            )
        if isinstance(r, Concat):
            nullable, first, last = self._analyse(r.items[0])
            for item in r.items[1:]:
                n2, f2, l2 = self._analyse(item)
                for i in last:  # a letter ending the left part is followed
                    self._follow.setdefault(i, set()).update(f2)  # by f2
                first = first | f2 if nullable else first
                last = last | l2 if n2 else l2
                nullable = nullable and n2
            return nullable, first, last
        if isinstance(r, Star):
            _, first, last = self._analyse(r.inner)
            for i in last:  # after the last letter, the star can loop
                self._follow.setdefault(i, set()).update(first)
            return True, first, last
        raise TypeError(f"unknown node {r!r}")

    def table(self) -> str:
        """
        Text table ``position | letter | followpos`` (as in the Dragon book).
        """
        lines = ["pos | letter | followpos", "----+--------+----------"]
        for i in sorted(self.symbol_at):
            follow = "{" + ", ".join(map(str, sorted(self.followpos[i]))) + "}"
            lines.append(f"{i:>3} | {self.symbol_at[i]:^6} | {follow}")
        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    def to_glushkov_nfa(self, input_symbols: Iterable[str] = ()):  # noqa: ANN201
        """
        Glushkov automaton: states ``0`` (initial) and one state per
        position; ``0 --a--> i`` for ``i ∈ firstpos`` labelled ``a``;
        ``i --a--> j`` for ``j ∈ followpos(i)`` labelled ``a``. Final
        states: ``lastpos`` (plus ``0`` if the expression is nullable).

        Complexity
        ----------
        O(|r|²).
        """
        from ..fa.nfa import ExtendedNFA

        alphabet = set(input_symbols) | set(self.symbol_at.values())
        transitions: Dict[int, Dict[str, Set[int]]] = {0: {}}
        for i in self.symbol_at:
            transitions[i] = {}
        for j in self.firstpos:
            transitions[0].setdefault(self.symbol_at[j], set()).add(j)
        for i, follow in self.followpos.items():
            for j in follow:
                transitions[i].setdefault(self.symbol_at[j], set()).add(j)
        finals = set(self.lastpos) | ({0} if self.nullable else set())
        return ExtendedNFA(
            states=set(transitions),
            input_symbols=alphabet,
            transitions=transitions,
            initial_state=0,
            final_states=finals,
        )

    def to_dfa(self, input_symbols: Iterable[str] = ()):  # noqa: ANN201
        """
        Direct regex → DFA construction (Aho, Sethi, Ullman, §3.9).

        The expression is augmented with an end marker ``#`` whose
        position is ``end``; DFA states are sets of positions, the initial
        state is ``firstpos(r#)``, and from a state ``S`` the letter ``a``
        leads to the union of ``followpos(p)`` for ``p ∈ S`` labelled ``a``.
        ``S`` is final iff it contains ``end``.

        Returns
        -------
        ExtendedDFA
            States are frozensets of positions (partial DFA: the empty set
            of positions is not created).

        Complexity
        ----------
        O(2^|r| · |Σ| · |r|) in the worst case, usually much less.

        Examples
        --------
        >>> from automata_extensions.regex import parse_regex
        >>> d = parse_regex('(a|b)*abb').positions().to_dfa()
        >>> len(d.states), d.accepts('babb'), d.accepts('abab')
        (4, True, False)
        """
        from ..fa.dfa import ExtendedDFA

        end = len(self.symbol_at) + 1
        follow = {i: set(f) for i, f in self.followpos.items()}
        for i in self.lastpos:
            follow[i].add(end)
        start = frozenset(self.firstpos | ({end} if self.nullable else set()))
        alphabet = sorted(set(input_symbols) | set(self.symbol_at.values()))

        transitions: Dict[FrozenSet[int], Dict[str, FrozenSet[int]]] = {}
        queue = deque([start])
        seen = {start}
        while queue:
            S = queue.popleft()
            transitions[S] = {}
            for a in alphabet:
                U = frozenset(
                    j for p in S if p != end and self.symbol_at[p] == a for j in follow[p]
                )
                if not U:
                    continue
                transitions[S][a] = U
                if U not in seen:
                    seen.add(U)
                    queue.append(U)
        partial = any(a not in t for t in transitions.values() for a in alphabet)
        return ExtendedDFA(
            states=set(transitions),
            input_symbols=set(alphabet),
            transitions=transitions,
            initial_state=start,
            final_states={S for S in transitions if end in S},
            allow_partial=partial,
        )
