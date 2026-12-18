"""
LanguageOperationsMixin: rational operations and quotients, built with
epsilon transitions (the textbook constructions).

Items of the specification: 42 (union with a new initial state),
45 (concatenation), 46 (Kleene star), 47 (left quotient by a word),
48 (right quotient by a word), 27/28 (prefix-closed languages).

automata-lib already offers ``NFA.union``, ``NFA.concatenate`` and
``NFA.kleene_star``; the methods below have different names so that they
never hide the library methods, and they work for **DFAs and NFAs alike**.
The union/intersection/difference *by product* are in
:class:`~automata_extensions.fa.mixins.relations.RelationsMixin`.
"""

from __future__ import annotations

from typing import Any, Dict, Hashable, Set

from ...utils.ordering import EPSILON

State = Hashable


def _tagged(automaton: Any, tag: int) -> Dict[Any, Dict[str, Set[Any]]]:
    """Transitions of ``automaton`` with every state ``q`` renamed ``(tag, q)``."""
    delta = automaton._delta()
    return {
        (tag, q): {a: {(tag, t) for t in targets} for a, targets in paths.items()}
        for q, paths in delta.items()
    }


class LanguageOperationsMixin:
    """Union, concatenation, star with epsilon transitions; quotients."""

    __slots__ = ()

    def _prepare(self, other: Any) -> Any:
        from .relations import other_as_extended

        other = other_as_extended(other)
        self._require_word_automaton("language operation")
        other._require_word_automaton("language operation")
        return other

    def epsilon_union(self, other: Any) -> Any:
        """
        Union with a new initial state (item 42): ``i --ε--> i1``,
        ``i --ε--> i2``. States of ``self`` become ``(1, q)``, those of
        ``other`` become ``(2, q)``.

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(|Q1| + |Q2| + |E1| + |E2|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> a = ExtendedDFA.from_regex('a+')
        >>> b = ExtendedDFA.from_regex('b+')
        >>> u = a.epsilon_union(b)
        >>> u.accepts('aa'), u.accepts('bb'), u.accepts('ab')
        (True, True, False)
        """
        other = self._prepare(other)
        table = {**_tagged(self, 1), **_tagged(other, 2)}
        initial = "i"
        table[initial] = {EPSILON: {(1, self.initial_state), (2, other.initial_state)}}
        finals = {(1, q) for q in self.final_states} | {(2, q) for q in other.final_states}
        return self._new_nfa(table, set(self.input_symbols) | set(other.input_symbols),
                             table, initial, finals)

    def concatenation(self, other: Any) -> Any:
        """
        Concatenation ``L(self)·L(other)`` (item 45): an epsilon transition
        goes from every final state of ``self`` to the initial state of
        ``other``; only the final states of ``other`` remain final.

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(|Q1| + |Q2| + |E1| + |E2|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> c = ExtendedDFA.from_regex('a').concatenation(ExtendedDFA.from_regex('b*'))
        >>> c.accepts('abb'), c.accepts('b')
        (True, False)
        """
        other = self._prepare(other)
        table = {**_tagged(self, 1), **_tagged(other, 2)}
        for q in self.final_states:
            table[(1, q)].setdefault(EPSILON, set()).add((2, other.initial_state))
        finals = {(2, q) for q in other.final_states}
        return self._new_nfa(table, set(self.input_symbols) | set(other.input_symbols),
                             table, (1, self.initial_state), finals)

    def star(self) -> Any:
        """
        Kleene star (item 46): a new state ``s``, initial **and** final,
        with ``s --ε--> i`` and ``f --ε--> s`` for every final state ``f``.

        The new state is necessary: making the old initial state final
        would be wrong when transitions come back to it (classical
        mistake).

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> s = ExtendedDFA.from_regex('ab').star()
        >>> s.accepts(''), s.accepts('abab'), s.accepts('aba')
        (True, True, False)
        """
        self._require_word_automaton("star")
        table = _tagged(self, 1)
        new = "s"
        table[new] = {EPSILON: {(1, self.initial_state)}}
        for q in self.final_states:
            table[(1, q)].setdefault(EPSILON, set()).add(new)
        return self._new_nfa(table, self.input_symbols, table, new, {new})

    # ------------------------------------------------------------------ #
    # Quotients by a word
    # ------------------------------------------------------------------ #
    def left_quotient_word(self, word: str) -> Any:
        """
        Left quotient ``word⁻¹L = {u : word·u ∈ L}`` (item 47).

        The word is read from the initial state; the set of states reached
        becomes the new starting point. For a DFA, it is a single state and
        the result is the same DFA with another initial state.

        Named ``..._word`` so as not to hide automata-lib's
        ``NFA.left_quotient`` (quotient by another *automaton*).

        Complexity
        ----------
        O(|w| · (|Q| + |E|)) + O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA.from_regex('abc|abd')
        >>> q = d.left_quotient_word('ab')
        >>> q.accepts('c'), q.accepts('d'), q.accepts('abc')
        (True, True, False)
        """
        self._require_word_automaton("left_quotient_word")
        reached = self.run(word).steps[-1].states
        if self._is_dfa():
            if reached:
                return self._new_dfa(self.states, self.input_symbols, self.transitions,
                                     next(iter(reached)), self.final_states)
            return _empty_like(self)
        delta = self._delta()
        new = "w"
        while new in self.states:
            new += "'"
        delta = {q: dict(p) for q, p in delta.items()}
        delta[new] = {EPSILON: reached} if reached else {}
        return self._new_nfa(set(self.states) | {new}, self.input_symbols, delta,
                             new, self.final_states)

    def right_quotient_word(self, word: str) -> Any:
        """
        Right quotient ``L·word⁻¹ = {u : u·word ∈ L}`` (item 48).

        Dual of the left quotient (``L·w⁻¹ = rev(rev(w)⁻¹·rev(L))``):
        instead of moving the initial state, we change the final states —
        ``q`` becomes final iff reading ``word`` from ``q`` can reach a final
        state. The transitions are unchanged, so a DFA stays a DFA.

        Complexity
        ----------
        O(|Q| · |w| · (|Q| + |E|)).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA.from_regex('a*b')
        >>> q = d.right_quotient_word('b')
        >>> q.accepts('aa'), q.accepts('ab')
        (True, False)
        """
        self._require_word_automaton("right_quotient_word")
        delta = self._delta()
        finals = frozenset(self.final_states)
        new_finals = set()
        for q in self.states:
            current = self._closure_with(delta, [q])
            for a in word:
                current = self._step(delta, current, a)
            if current & finals:
                new_finals.add(q)
        if self._is_dfa():
            return self._new_dfa(self.states, self.input_symbols, self.transitions,
                                 self.initial_state, new_finals)
        return self._new_nfa(self.states, self.input_symbols, delta,
                             self.initial_state, new_finals)

    # ------------------------------------------------------------------ #
    # Prefix-closed languages (items 27 and 28)
    # ------------------------------------------------------------------ #
    def is_prefix_closed(self) -> bool:
        """
        True if every prefix of a word of L is in L (item 27).

        For a DFA: L is prefix-closed iff every *useful* state is final
        (if a useful state ``q`` were not final, a word ``u`` leading to
        ``q`` would be a prefix of a word ``uv`` of L, with ``u ∉ L``).
        An NFA is determinised first (the criterion is false for NFAs).

        Complexity
        ----------
        O(|Q| + |E|) for a DFA.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> ExtendedDFA.from_regex('a*b?').is_prefix_closed()
        True
        >>> ExtendedDFA.from_regex('ab').is_prefix_closed()
        False
        """
        dfa = self.determinize()
        return dfa.useful_states() <= frozenset(dfa.final_states)

    def prefix_closed_sublanguage(self) -> Any:
        """
        Largest prefix-closed sub-language of L (item 28):
        ``{w ∈ L : every prefix of w is in L}``.

        In a DFA, the run of such a word only visits final states: we keep
        the final states and delete every transition leading to a
        non-final state. If the initial state is not final, the result is
        the empty language.

        Returns
        -------
        ExtendedDFA

        Complexity
        ----------
        O(|Q| + |E|) for a DFA.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> p = ExtendedDFA.from_regex('a*|bb').prefix_closed_sublanguage()
        >>> p.accepts('aaa'), p.accepts('bb')
        (True, False)
        """
        dfa = self.determinize()
        if dfa.initial_state not in dfa.final_states:
            return _empty_like(dfa)
        return dfa.induced_subautomaton(dfa.final_states)


def _empty_like(automaton: Any) -> Any:
    """Smallest DFA of the empty language over the same alphabet."""
    return automaton._new_dfa({"∅"}, automaton.input_symbols, {"∅": {}}, "∅", set())
