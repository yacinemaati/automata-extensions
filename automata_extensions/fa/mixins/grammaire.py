"""
GrammaireMixin: automaton → regular grammar (items 55 and 56).

Right-linear grammar of an automaton: one non-terminal per state,

* ``p → a q`` for each transition ``p --a--> q``;
* ``p → q``   for each epsilon transition;
* ``p → ε``   for each final state p;

the axiom is the initial state. A run of the automaton on w is exactly a
(rightmost = leftmost) derivation of w, so the derivation tree of a word
is a « comb » that follows the run.
"""

from __future__ import annotations

from typing import Any, Dict, Hashable, Optional

from ...utils.ordering import EPSILON, sorted_states, state_label

State = Hashable


class GrammaireMixin:
    """Conversions to grammars and derivation trees."""

    __slots__ = ()

    def _nonterminal_names(self) -> Dict[State, str]:
        """A non-terminal name for each state (distinct from the letters)."""
        names: Dict[State, str] = {}
        used = set(self.input_symbols)
        for q in sorted_states(self.states):
            base = state_label(q)
            name = base if base not in used and base.strip() == base and base else f"Q{base}"
            while name in used:
                name += "'"
            used.add(name)
            names[q] = name
        return names

    def to_grammar(self) -> Any:
        """
        Right-linear grammar generating the language (item 55,
        automaton → grammar).

        Returns
        -------
        RegularGrammar

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '1', 'b': '0'}},
        ...     initial_state='0', final_states={'1'})
        >>> print(d.to_grammar())
        0 → a1 | b0
        1 → a1 | b0 | ε
        """
        self._require_word_automaton("to_grammar")
        from ...grammar.grammar import Production, RegularGrammar

        names = self._nonterminal_names()
        productions = []
        for p, a, q in self._edges():
            body = (names[q],) if a == EPSILON else (a, names[q])
            productions.append(Production((names[p],), body))
        for q in sorted_states(self.final_states):
            productions.append(Production((names[q],), ()))
        productions.sort(key=lambda pr: (pr.lhs != (names[self.initial_state],),))
        return RegularGrammar(set(names.values()), set(self.input_symbols),
                              productions, names[self.initial_state])

    def to_left_grammar(self) -> Any:
        """
        Left-linear grammar generating the language: ``q → p a`` for each
        transition ``p --a--> q``, ``q0 → ε``, and a new axiom ``S → f``
        for each final state f (the derivation reads the word backwards).

        Returns
        -------
        RegularGrammar

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> g = ExtendedDFA.from_regex('ab*').to_left_grammar()
        >>> g.is_left_linear(), g.accepts('abb'), g.accepts('ba')
        (True, True, False)
        """
        self._require_word_automaton("to_left_grammar")
        from ...grammar.grammar import Production, RegularGrammar

        names = self._nonterminal_names()
        start = "S"
        while start in names.values() or start in self.input_symbols:
            start += "'"
        productions = [Production((start,), (names[f],))
                       for f in sorted_states(self.final_states)]
        for p, a, q in self._edges():
            body = (names[p],) if a == EPSILON else (names[p], a)
            productions.append(Production((names[q],), body))
        productions.append(Production((names[self.initial_state],), ()))
        return RegularGrammar(set(names.values()) | {start}, set(self.input_symbols),
                              productions, start)

    def derivation_tree(self, word: str) -> Optional[Any]:
        """
        Derivation tree of ``word`` in the right-linear grammar of the
        automaton (item 56), or None if the word is rejected.

        Complexity
        ----------
        O(|w|³) (Earley), O(|w|) for a DFA in practice.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1', '2'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '2'}, '2': {'a': '0'}},
        ...     initial_state='0', final_states={'0'})
        >>> d.derivation_tree('aaa').sequence()
        '0 => a1 => aa2 => aaa0 => aaa'
        """
        return self.to_grammar().parse(word)
