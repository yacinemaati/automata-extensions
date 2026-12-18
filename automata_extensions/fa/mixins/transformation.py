"""
TransformationMixin: classical transformations of finite automata.

Items of the specification: 20 (is complete), 21 (completion),
22 (complement), 33 (is deterministic), 35 (determinisation),
36 (reverse), 37 (epsilon removal), 38 (universality).

Each transformation returns a **new** automaton, so they can be chained::

    nfa.remove_epsilon_transitions().determinize().complement().minimize()
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, FrozenSet, Hashable, Mapping, Optional, Set

from ...utils.ordering import EPSILON, fresh_state, sorted_states

State = Hashable


class TransformationMixin:
    """Completion, complement, determinisation, reverse, epsilon removal."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Determinism
    # ------------------------------------------------------------------ #
    def is_deterministic(self) -> bool:
        """
        True if there is no epsilon transition and at most one transition
        per state and per symbol (item 33). An ``NFA`` object can be
        deterministic.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_word_automaton("is_deterministic")
        for paths in self._delta().values():
            for symbol, targets in paths.items():
                if symbol == EPSILON or len(targets) > 1:
                    return False
        return True

    def determinize(self, complete: bool = False) -> Any:
        """
        Subset construction (items 35 and 52): equivalent DFA whose states
        are the *accessible* sets of states of the NFA (epsilon closures
        included).

        Parameters
        ----------
        complete : bool, default False
            If ``True``, the empty set ``∅`` is kept as a sink state so that
            the DFA is complete; otherwise the DFA may be partial.

        Returns
        -------
        ExtendedDFA
            States are frozensets of states of ``self``. For a DFA the result
            is the same DFA (states are not renamed).

        Complexity
        ----------
        O(2^|Q| · |Σ| · (|Q| + |E|)) in the worst case; only accessible
        subsets are built, which is usually far fewer.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA(states={'0', '1', '2'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': {'0', '1'}, 'b': {'0'}}, '1': {'b': {'2'}}, '2': {}},
        ...     initial_state='0', final_states={'2'})
        >>> d = n.determinize()
        >>> len(d.states), d.accepts('aab'), d.accepts('aba')
        (3, True, False)
        """
        self._require_word_automaton("determinize")
        if self._is_dfa():
            return self._new_dfa(self.states, self.input_symbols,
                                 {q: dict(t) for q, t in self.transitions.items()},
                                 self.initial_state, self.final_states)
        delta = self._delta()
        finals = frozenset(self.final_states)
        alphabet = self._alphabet()
        start = self._closure_with(delta, [self.initial_state])
        transitions: Dict[FrozenSet[State], Dict[str, FrozenSet[State]]] = {}
        queue = deque([start])
        seen = {start}
        while queue:
            S = queue.popleft()
            transitions[S] = {}
            for a in alphabet:
                T = self._step(delta, S, a)
                if not T and not complete:
                    continue
                transitions[S][a] = T
                if T not in seen:
                    seen.add(T)
                    queue.append(T)
        return self._new_dfa(
            transitions, self.input_symbols, transitions, start,
            [S for S in transitions if S & finals],
        )

    def to_dfa(self) -> Any:
        """Alias of :meth:`determinize` (naming convention ``to_xxx``)."""
        return self.determinize()

    def to_nfa(self) -> Any:
        """
        The same automaton as an ``ExtendedNFA`` (a DFA is a particular NFA).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self._as_nfa()

    # ------------------------------------------------------------------ #
    # Epsilon transitions
    # ------------------------------------------------------------------ #
    def remove_epsilon_transitions(self) -> Any:
        """
        Equivalent NFA without epsilon transitions (item 37).

        With ``C(q)`` the epsilon closure of ``q``:

        * ``δ'(q, a) = C( δ(C(q), a) )``;
        * ``q`` is final iff ``C(q)`` contains a final state.

        The set of states is unchanged.

        Complexity
        ----------
        O(|Q| · |Σ| · (|Q| + |E|)).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA(states={'p', 'q'}, input_symbols={'a'},
        ...     transitions={'p': {'': {'q'}}, 'q': {'a': {'q'}}},
        ...     initial_state='p', final_states={'q'})
        >>> m = n.remove_epsilon_transitions()
        >>> m.is_deterministic(), sorted(m.final_states), m.accepts('aa')
        (True, ['p', 'q'], True)
        """
        self._require_word_automaton("remove_epsilon_transitions")
        delta = self._delta()
        finals = frozenset(self.final_states)
        table: Dict[State, Dict[str, FrozenSet[State]]] = {}
        new_finals = set()
        for q in self.states:
            closure = self._closure_with(delta, [q])
            if closure & finals:
                new_finals.add(q)
            table[q] = {}
            for a in self._alphabet():
                target = self._step(delta, closure, a)
                if target:
                    table[q][a] = target
        return self._new_nfa(self.states, self.input_symbols, table,
                             self.initial_state, new_finals)

    # ------------------------------------------------------------------ #
    # Completion and complement
    # ------------------------------------------------------------------ #
    def is_complete(self) -> bool:
        """
        True if every state has (at least) one transition for every symbol
        of the alphabet (item 20).

        Complexity
        ----------
        O(|Q| · |Σ|).
        """
        self._require_word_automaton("is_complete")
        delta = self._delta()
        return all(delta[q].get(a) for q in self.states for a in self.input_symbols)

    def complete(self, sink: Optional[State] = None) -> Any:
        """
        Completion (item 21): a sink state (non final, looping on every
        symbol) receives all the missing transitions. The language is
        unchanged. If the automaton is already complete, an identical copy
        is returned (no useless sink).

        Parameters
        ----------
        sink : state, optional
            Name of the sink state (default ``'⊥'``, renamed if taken).

        Returns
        -------
        ExtendedDFA or ExtendedNFA
            Same kind of automaton as ``self``.

        Complexity
        ----------
        O(|Q| · |Σ|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '0'}}, initial_state='0',
        ...     final_states={'0'}, allow_partial=True)
        >>> c = d.complete()
        >>> c.is_complete(), sorted(c.states), c.transitions['0']['b']
        (True, ['0', '⊥'], '⊥')
        """
        self._require_word_automaton("complete")
        if sink is None:
            sink = fresh_state(self.states, "⊥")
        elif sink in self.states:
            raise ValueError(f"the sink state {sink!r} already exists")
        delta = self._delta()
        if self.is_complete():
            states = set(self.states)
        else:
            states = set(self.states) | {sink}
            delta[sink] = {}
        table: Dict[State, Dict[str, Any]] = {}
        for q in states:
            table[q] = {}
            for a in self.input_symbols:
                targets = delta[q].get(a) or frozenset({sink})
                table[q][a] = next(iter(targets)) if self._is_dfa() else targets
            if not self._is_dfa() and EPSILON in delta[q]:
                table[q][EPSILON] = delta[q][EPSILON]
        if self._is_dfa():
            return self._new_dfa(states, self.input_symbols, table,
                                 self.initial_state, self.final_states)
        return self._new_nfa(states, self.input_symbols, table,
                             self.initial_state, self.final_states)

    def complement(self, *, retain_names: bool = False, minify: bool = False) -> Any:
        """
        Complement of the language over the same alphabet (item 22).

        The automaton is first determinised (an NFA cannot be complemented
        by swapping its final states!) and **completed** (otherwise the
        words that block would be lost), then final and non-final states
        are exchanged.

        Parameters
        ----------
        retain_names, minify : bool
            Same keyword arguments as automata-lib's ``DFA.complement``
            (kept for compatibility). ``minify=True`` minimises the result
            with :meth:`minimize`; ``retain_names`` is then passed as
            ``keep_original_names``.

        Returns
        -------
        ExtendedDFA

        Complexity
        ----------
        O(|Q| · |Σ|) for a DFA (plus the determinisation for an NFA).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1'}, '1': {}}, initial_state='0',
        ...     final_states={'1'}, allow_partial=True)
        >>> c = d.complement()
        >>> c.accepts('a'), c.accepts(''), c.accepts('ab')
        (False, True, True)
        """
        dfa = self.determinize().complete()
        result = self._new_dfa(dfa.states, dfa.input_symbols, dfa.transitions,
                               dfa.initial_state,
                               frozenset(dfa.states) - frozenset(dfa.final_states))
        if minify:
            return result.minimize(keep_original_names=retain_names)
        return result

    def is_universal(self) -> bool:
        """
        Universality (item 38): the language is Σ* iff its complement is
        empty.

        Complexity
        ----------
        O(|Q| · |Σ|) for a DFA (plus determinisation for an NFA).
        """
        return self.complement().is_empty()

    # ------------------------------------------------------------------ #
    # Reverse (mirror)
    # ------------------------------------------------------------------ #
    def reverse(self) -> Any:
        """
        Automaton of the mirror language (item 36): every transition is
        reversed, the old final states become initial (through a new
        initial state and epsilon transitions when there are several) and
        the old initial state becomes the only final state.

        Returns
        -------
        ExtendedNFA
            The reverse of a DFA is in general non-deterministic.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA.from_regex('ab*', input_symbols={'a', 'b'})
        >>> r = n.reverse()
        >>> r.accepts('bba'), r.accepts('abb')
        (True, False)
        """
        self._require_word_automaton("reverse")
        table: Dict[State, Dict[str, Set[State]]] = {q: {} for q in self.states}
        for p, a, q in self._edges():
            table[q].setdefault(a, set()).add(p)
        finals = sorted_states(self.final_states)
        states = set(self.states)
        if len(finals) == 1:
            initial = finals[0]
        else:
            initial = fresh_state(states, "i")
            states.add(initial)
            table[initial] = {EPSILON: set(finals)} if finals else {}
        return self._new_nfa(states, self.input_symbols, table, initial,
                             {self.initial_state})

    # ------------------------------------------------------------------ #
    # Renaming
    # ------------------------------------------------------------------ #
    def rename_states(self, mapping: Optional[Mapping[State, State]] = None,
                      prefix: str = "q") -> Any:
        """
        Copy of the automaton with renamed states.

        Parameters
        ----------
        mapping : dict, optional
            Explicit renaming (must be injective; states absent from the
            mapping keep their name). If omitted, states are
            renamed ``q0, q1, ...`` in BFS order from the initial state
            (unreachable states last) -- handy after a determinisation
            whose states are frozensets.
        prefix : str, default 'q'
            Prefix of the automatic names.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA.from_regex('ab', input_symbols={'a', 'b'})
        >>> sorted(n.determinize().rename_states().states)
        ['q0', 'q1', 'q2']
        """
        self._require_word_automaton("rename_states")
        if mapping is None:
            order = self.bfs()
            order += [q for q in sorted_states(self.states) if q not in set(order)]
            mapping = {q: f"{prefix}{i}" for i, q in enumerate(order)}
        unknown = set(mapping) - set(self.states)
        if unknown:
            raise ValueError(f"unknown states in the mapping: {sorted(map(str, unknown))}")
        mapping = {q: mapping.get(q, q) for q in self.states}  # others keep their name
        if len(set(mapping.values())) != len(mapping):
            raise ValueError("the mapping must be injective")
        delta = self._delta()
        table = {
            mapping[q]: {a: frozenset(mapping[t] for t in ts) for a, ts in delta[q].items()}
            for q in self.states
        }
        finals = {mapping[q] for q in self.final_states}
        if self._is_dfa():
            table = {q: {a: next(iter(t)) for a, t in p.items()} for q, p in table.items()}
            return self._new_dfa(table, self.input_symbols, table,
                                 mapping[self.initial_state], finals)
        return self._new_nfa(table, self.input_symbols, table,
                             mapping[self.initial_state], finals)
