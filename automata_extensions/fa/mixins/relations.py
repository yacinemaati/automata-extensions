"""
RelationsMixin: product of automata and relations between languages.

Items of the specification: 23 (lazy Cartesian product), 24 (inclusion),
25 (equality), 26 (isomorphism), 42/43/44 (union, intersection and
difference by product), plus the *counter-example* generator suggested in
§2.5 (a shortest word that distinguishes two languages).

Alphabets
---------
Comparing automata over different alphabets is a classical mistake. The
product works over the **union** of the two alphabets: a symbol unknown to
one automaton simply blocks it (implicit sink, written ``None``).
"""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, Hashable, List, Optional, Tuple, Union

from ...utils.ordering import sorted_states

State = Hashable
Rule = Union[str, Callable[[bool, bool], bool]]

_RULES: Dict[str, Callable[[bool, bool], bool]] = {
    "intersection": lambda x, y: x and y,
    "union": lambda x, y: x or y,
    "difference": lambda x, y: x and not y,
    "symmetric_difference": lambda x, y: x != y,
}


class RelationsMixin:
    """Product construction, inclusion, equality, isomorphism."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Product
    # ------------------------------------------------------------------ #
    def _product_table(self, other: Any) -> Tuple[Dict, Tuple, List[str], Any, Any]:
        """
        Lazy product of the determinised automata: only the pairs that are
        accessible from (initial, initial) are built (BFS). Missing
        transitions lead to ``None`` (implicit sink).
        """
        left = self.determinize()
        right = other.determinize() if hasattr(other, "determinize") else _extend(other)
        alphabet = sorted(set(left.input_symbols) | set(right.input_symbols))
        start = (left.initial_state, right.initial_state)
        table: Dict[Tuple, Dict[str, Tuple]] = {}
        queue = deque([start])
        seen = {start}
        while queue:
            pair = queue.popleft()
            p, q = pair
            table[pair] = {}
            for a in alphabet:
                p2 = left.transitions.get(p, {}).get(a) if p is not None else None
                q2 = right.transitions.get(q, {}).get(a) if q is not None else None
                if p2 is None and q2 is None:
                    continue  # both blocked: nothing can be accepted anymore
                target = (p2, q2)
                table[pair][a] = target
                if target not in seen:
                    seen.add(target)
                    queue.append(target)
        return table, start, alphabet, left, right

    def product(self, other: Any, operation: Rule = "intersection") -> Any:
        """
        Cartesian product of two automata (item 23), built lazily: only the
        pairs of states accessible from the pair of initial states.

        Parameters
        ----------
        other : FA
            Another automaton (DFA or NFA; NFAs are determinised first).
        operation : str or callable, default 'intersection'
            Which pairs are final: ``'intersection'`` (both final),
            ``'union'`` (at least one), ``'difference'`` (left final, right
            not), ``'symmetric_difference'``, or any function
            ``f(left_is_final, right_is_final) -> bool``.

        Returns
        -------
        ExtendedDFA
            States are pairs ``(p, q)``; ``None`` stands for the implicit
            sink of an automaton that is blocked.

        Complexity
        ----------
        O(|Q1| · |Q2| · |Σ|) for two DFAs.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> even_a = ExtendedDFA.from_regex('(b*ab*a)*b*')
        >>> ends_b = ExtendedDFA.from_regex('(a|b)*b')
        >>> p = even_a.product(ends_b, 'intersection')
        >>> p.accepts('aab'), p.accepts('ab'), p.accepts('aa')
        (True, False, False)
        """
        rule = _RULES.get(operation) if isinstance(operation, str) else operation
        if rule is None:
            raise ValueError(f"unknown operation {operation!r}; use one of {list(_RULES)}")
        table, start, alphabet, left, right = self._product_table(other)
        lf, rf = frozenset(left.final_states), frozenset(right.final_states)
        finals = [pair for pair in table if rule(pair[0] in lf, pair[1] in rf)]
        return self._new_dfa(table, alphabet, table, start, finals)

    # ------------------------------------------------------------------ #
    # Language relations
    # ------------------------------------------------------------------ #
    def distinguishing_word(self, other: Any) -> Optional[str]:
        """
        A shortest word accepted by exactly one of the two automata, or
        ``None`` if they recognise the same language (§2.5: counter-example
        generation).

        BFS in the product automaton with the rule "exactly one is final";
        the first final pair reached gives the shortest word.

        Complexity
        ----------
        O(|Q1| · |Q2| · |Σ|) for two DFAs.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> a = ExtendedDFA.from_regex('a*')
        >>> b = ExtendedDFA.from_regex('a*|b')
        >>> a.distinguishing_word(b)
        'b'
        """
        table, start, _, left, right = self._product_table(other)
        lf, rf = frozenset(left.final_states), frozenset(right.final_states)
        word = {start: ""}
        queue = deque([start])
        while queue:
            pair = queue.popleft()
            if (pair[0] in lf) != (pair[1] in rf):
                return word[pair]
            for a, target in sorted(table[pair].items()):
                if target not in word:
                    word[target] = word[pair] + a
                    queue.append(target)
        return None

    def language_subset(self, other: Any) -> bool:
        """
        Inclusion ``L(self) ⊆ L(other)`` (item 24): true iff
        ``L(self) ∩ complement(L(other))`` is empty, i.e. iff the product
        with rule "difference" has no accessible final state.

        Complexity
        ----------
        O(|Q1| · |Q2| · |Σ|) for two DFAs.
        """
        return self.product(other, "difference").is_empty()

    def language_superset(self, other: Any) -> bool:
        """Inclusion ``L(self) ⊇ L(other)``."""
        return other_as_extended(other).language_subset(self)

    def language_equals(self, other: Any) -> bool:
        """
        Equality of languages (item 25), by double inclusion.

        Complexity
        ----------
        O(|Q1| · |Q2| · |Σ|) for two DFAs.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> a = ExtendedDFA.from_regex('(a|b)*')
        >>> b = ExtendedDFA.from_regex('(a*b*)*')
        >>> a.language_equals(b)
        True
        """
        return self.language_subset(other) and self.language_superset(other)

    def is_equivalent(self, other: Any) -> bool:
        """Same as :meth:`language_equals` (two automata are *equivalent*)."""
        return self.language_equals(other)

    def language_disjoint(self, other: Any) -> bool:
        """
        True if no word is accepted by both automata (empty intersection).

        Complexity
        ----------
        O(|Q1| · |Q2| · |Σ|) for two DFAs.
        """
        return self.product(other, "intersection").is_empty()

    # ------------------------------------------------------------------ #
    # Isomorphism
    # ------------------------------------------------------------------ #
    def find_isomorphism(self, other: Any) -> Optional[Dict[State, State]]:
        """
        A bijection between the states of ``self`` and ``other`` preserving
        the initial state, the final states and every transition (with its
        label), or ``None`` (item 26). This is *equality up to renaming of
        the states*, a much stronger relation than language equality.

        Algorithm: states are first grouped by an invariant signature
        (final?, initial?, number of outgoing/incoming transitions per
        symbol); then a backtracking search extends a partial bijection
        and checks the transitions of each new pair. For two DFAs whose
        states are all accessible, the bijection is forced by a BFS from
        the initial states (no backtracking happens).

        Complexity
        ----------
        O(|Q| + |E|) for accessible DFAs; exponential in the worst case for
        NFAs (graph isomorphism).
        """
        if len(self.states) != len(other.states) or (
            set(self.input_symbols) != set(other.input_symbols)
        ):
            return None
        d1, d2 = self._delta(), other_as_extended(other)._delta()

        def signature(delta: Dict, q: State, automaton: Any) -> Tuple:
            out = tuple(sorted((a, len(t)) for a, t in delta[q].items()))
            inc: Dict[str, int] = {}
            for p in delta:
                for a, t in delta[p].items():
                    if q in t:
                        inc[a] = inc.get(a, 0) + 1
            return (q in automaton.final_states, q == automaton.initial_state,
                    out, tuple(sorted(inc.items())))

        sig1 = {q: signature(d1, q, self) for q in self.states}
        sig2 = {q: signature(d2, q, other) for q in other.states}
        if sorted(map(repr, sig1.values())) != sorted(map(repr, sig2.values())):
            return None

        order = self.bfs()
        order += [q for q in sorted_states(self.states) if q not in set(order)]
        mapping: Dict[State, State] = {}
        used = set()

        def consistent(p: State, q: State) -> bool:
            for a, targets in d1[p].items():
                images = d2[q].get(a, frozenset())
                if len(images) != len(targets):
                    return False
                for t in targets:
                    if t in mapping and mapping[t] not in images:
                        return False
            for r, image in mapping.items():  # transitions towards p
                for a, targets in d1[r].items():
                    if (p in targets) != (q in d2[image].get(a, frozenset())):
                        return False
            return True

        def extend(index: int) -> bool:
            if index == len(order):
                return True
            p = order[index]
            for q in sorted_states(other.states):
                if q in used or sig1[p] != sig2[q] or not consistent(p, q):
                    continue
                mapping[p] = q
                used.add(q)
                if extend(index + 1):
                    return True
                del mapping[p]
                used.discard(q)
            return False

        return dict(mapping) if extend(0) else None

    def is_isomorphic(self, other: Any) -> bool:
        """
        True if the two automata are equal up to a renaming of the states
        (item 26). See :meth:`find_isomorphism`.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> a = ExtendedDFA.from_regex('(ab)*')
        >>> a.is_isomorphic(a.rename_states(prefix='s'))
        True
        """
        return self.find_isomorphism(other) is not None


def _extend(automaton: Any) -> Any:
    """Convert a plain automata-lib DFA/NFA into an extended one."""
    from automata.fa.dfa import DFA

    from ..dfa import ExtendedDFA
    from ..nfa import ExtendedNFA

    params = dict(automaton.input_parameters)
    if isinstance(automaton, DFA):
        return ExtendedDFA(**params)
    return ExtendedNFA(**params).determinize()


def other_as_extended(automaton: Any) -> Any:
    """Return ``automaton`` as an extended automaton (no-op if already)."""
    if hasattr(automaton, "determinize"):
        return automaton
    from automata.fa.dfa import DFA

    from ..dfa import ExtendedDFA
    from ..nfa import ExtendedNFA

    params = dict(automaton.input_parameters)
    return ExtendedDFA(**params) if isinstance(automaton, DFA) else ExtendedNFA(**params)
