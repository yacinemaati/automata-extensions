"""
AccessibilityMixin: accessible, co-accessible and useful states, trimming.

Items of the specification: 3, 4 (accessible), 5, 6 (co-accessible),
7 (useful), 8 (trim), 9 (is trim), 19 (induced sub-automaton).

Definitions
-----------
* ``q`` is **accessible** if there is a path from the initial state to ``q``;
* ``q`` is **co-accessible** if there is a path from ``q`` to a final state;
* ``q`` is **useful** if it is both. Removing the other states (*trimming*,
  « émonder ») does not change the language.
"""

from __future__ import annotations

from typing import Any, FrozenSet, Hashable, Iterable, Set

State = Hashable


class AccessibilityMixin:
    """Accessible / co-accessible / useful states and trimming."""

    __slots__ = ()

    def accessible_states(self) -> FrozenSet[State]:
        """
        States reachable from the initial state (item 3), by an iterative
        depth-first search.

        Returns
        -------
        frozenset
            The accessible states.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'q0', 'q1', 'q2'}, input_symbols={'a', 'b'},
        ...     transitions={'q0': {'a': 'q1'}, 'q1': {'b': 'q1'}, 'q2': {'a': 'q2'}},
        ...     initial_state='q0', final_states={'q1'}, allow_partial=True)
        >>> sorted(d.accessible_states())
        ['q0', 'q1']
        """
        return self.reachable_states(self.initial_state)

    def is_accessible(self, state: State) -> bool:
        """
        Test whether ``state`` is accessible (item 4).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._check_state(state)
        return state in self.accessible_states()

    def coaccessible_states(self) -> FrozenSet[State]:
        """
        States from which a final state can be reached (item 5).

        The search starts from all the final states and follows the
        transitions **backwards** (i.e. it is a traversal of the reversed
        automaton).

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'q0', 'q1', 'q2'}, input_symbols={'a'},
        ...     transitions={'q0': {'a': 'q1'}, 'q1': {'a': 'q2'}, 'q2': {'a': 'q2'}},
        ...     initial_state='q0', final_states={'q1'})
        >>> sorted(d.coaccessible_states())
        ['q0', 'q1']
        """
        pred = self._predecessor_map()
        seen: Set[State] = set(self.final_states)
        stack = list(self.final_states)
        while stack:
            q = stack.pop()
            for p in pred[q]:
                if p not in seen:
                    seen.add(p)
                    stack.append(p)
        return frozenset(seen)

    def is_coaccessible(self, state: State) -> bool:
        """
        Test whether ``state`` is co-accessible (item 6).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._check_state(state)
        return state in self.coaccessible_states()

    def useful_states(self) -> FrozenSet[State]:
        """
        Useful states = accessible ∩ co-accessible (item 7).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self.accessible_states() & self.coaccessible_states()

    def is_trim(self) -> bool:
        """
        Test whether every state is useful (item 9).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self.useful_states() == frozenset(self.states)

    def trim(self) -> Any:
        """
        Trimmed automaton (« émondé ») : restriction to the useful states
        (item 8). The language is unchanged. A DFA stays a DFA (possibly
        partial), an NFA stays an NFA.

        If the language is empty, no state is useful; since an automaton
        needs an initial state, the result is then the initial state alone,
        non final, without transitions.

        Returns
        -------
        ExtendedDFA or ExtendedNFA
            A new automaton; ``self`` is not modified.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'q0', 'q1', 'sink'}, input_symbols={'a', 'b'},
        ...     transitions={'q0': {'a': 'q1', 'b': 'sink'}, 'q1': {'a': 'q1', 'b': 'sink'},
        ...                  'sink': {'a': 'sink', 'b': 'sink'}},
        ...     initial_state='q0', final_states={'q1'})
        >>> t = d.trim()
        >>> sorted(t.states), t.accepts('aa'), t.is_trim()
        (['q0', 'q1'], True, True)
        """
        useful = self.useful_states()
        if self.initial_state not in useful:
            useful = frozenset({self.initial_state})
        return self.induced_subautomaton(useful)

    def induced_subautomaton(self, states: Iterable[State]) -> Any:
        """
        Sub-automaton induced by a set of states (item 19): we keep these
        states and the transitions whose source **and** target belong to it.

        Parameters
        ----------
        states : iterable of states
            Must contain the initial state.

        Returns
        -------
        ExtendedDFA or ExtendedNFA
            Same kind of automaton as ``self``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_word_automaton("induced_subautomaton")
        kept = frozenset(states)
        unknown = kept - frozenset(self.states)
        if unknown:
            raise ValueError(f"unknown states: {sorted(map(str, unknown))}")
        if self.initial_state not in kept:
            raise ValueError("the induced sub-automaton must keep the initial state")
        delta = self._delta()
        finals = frozenset(self.final_states) & kept
        if self._is_dfa():
            table = {
                q: {a: next(iter(t)) for a, t in delta[q].items() if next(iter(t)) in kept}
                for q in kept
            }
            return self._new_dfa(kept, self.input_symbols, table, self.initial_state, finals)
        table = {
            q: {a: t & kept for a, t in delta[q].items() if t & kept} for q in kept
        }
        return self._new_nfa(kept, self.input_symbols, table, self.initial_state, finals)
