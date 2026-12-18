"""
MinimizationMixin: distinguishable states, Nerode equivalence, minimisation.

Items of the specification: 29 (distinguishable states, table filling),
30 (equivalence classes, stable partition), 31 (is minimal),
32 (minimisation by merging equivalent states), 50 (Brzozowski's
minimisation: reverse, determinise, reverse, determinise).

Convention: the minimal DFA is computed on the accessible part of the
(determinised) automaton. A partial DFA is handled with an *implicit* sink
state: the result is complete if ``self`` is complete and partial (without
sink) otherwise, which matches the two usual textbook conventions.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, FrozenSet, Hashable, List, Optional, Tuple

from ...utils.ordering import fresh_state, sorted_states, state_label

State = Hashable
Pair = FrozenSet[State]


class MinimizationMixin:
    """Table filling, Moore refinement, minimisation, Brzozowski."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _completed_dfa(self) -> Tuple[Any, Optional[State]]:
        """
        Determinised and completed automaton (on all its states) and the
        name of the sink added by the completion (None if none was added).
        """
        dfa = self.determinize()
        if dfa.is_complete():
            return dfa, None
        sink = fresh_state(dfa.states, "⊥")
        return dfa.complete(sink), sink

    # ------------------------------------------------------------------ #
    # Item 29: distinguishable pairs (table filling algorithm)
    # ------------------------------------------------------------------ #
    def distinguishable_pairs(self) -> Dict[Pair, int]:
        """
        Pairs of distinguishable states with the round at which they are
        marked (table filling algorithm, item 29).

        * round 0: ``{p, q}`` with exactly one final state (distinguished by
          the empty word);
        * round k: an unmarked ``{p, q}`` is marked if some letter ``a``
          leads to a pair marked at a round < k.

        A pair marked at round k is distinguished by a word of length k
        (and by no shorter word).

        Returns
        -------
        dict[frozenset, int]
            ``{frozenset({p, q}): round}``; unmarked pairs are equivalent.

        Complexity
        ----------
        O(|Q|² · |Σ| · r) where r <= |Q| is the number of rounds.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'A', 'B', 'C'}, input_symbols={'a'},
        ...     transitions={'A': {'a': 'B'}, 'B': {'a': 'C'}, 'C': {'a': 'C'}},
        ...     initial_state='A', final_states={'B', 'C'})
        >>> {tuple(sorted(p)): r for p, r in d.distinguishable_pairs().items()}
        {('A', 'B'): 0, ('A', 'C'): 0}
        """
        dfa, sink = self._completed_dfa()
        finals = frozenset(dfa.final_states)
        states = sorted_states(dfa.states)
        marked: Dict[Pair, int] = {}
        for p, q in combinations(states, 2):
            if (p in finals) != (q in finals):
                marked[frozenset({p, q})] = 0
        round_number = 0
        changed = True
        while changed:
            changed = False
            round_number += 1
            previous = dict(marked)  # snapshot: marks of the previous rounds
            for p, q in combinations(states, 2):
                pair = frozenset({p, q})
                if pair in marked:
                    continue
                for a in self._alphabet():
                    target = frozenset({dfa.transitions[p][a], dfa.transitions[q][a]})
                    if len(target) == 2 and target in previous:
                        marked[pair] = round_number
                        changed = True
                        break
        if sink is not None:
            marked = {pair: r for pair, r in marked.items() if sink not in pair}
        return marked

    def distinguishable_states(self) -> FrozenSet[Pair]:
        """
        Set of the distinguishable pairs ``{p, q}`` (see
        :meth:`distinguishable_pairs`).

        Complexity
        ----------
        O(|Q|² · |Σ| · |Q|).
        """
        return frozenset(self.distinguishable_pairs())

    def pair_table(self) -> str:
        """
        The table of the table filling algorithm, as drawn in class: a
        lower triangular matrix where cell (p, q) contains the round at
        which the pair was marked, or ``=`` if the states are equivalent.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'A', 'B', 'C'}, input_symbols={'a'},
        ...     transitions={'A': {'a': 'B'}, 'B': {'a': 'C'}, 'C': {'a': 'C'}},
        ...     initial_state='A', final_states={'B', 'C'})
        >>> print(d.pair_table())
          | A B
        --+----
        B | 0
        C | 0 =
        """
        marks = self.distinguishable_pairs()
        dfa = self.determinize()
        states = [state_label(q) for q in sorted_states(dfa.states)]
        raw = sorted_states(dfa.states)
        width = max(len(s) for s in states)
        cell = max([1] + [len(str(r)) for r in marks.values()])
        header = " " * width + " | " + " ".join(s.ljust(cell) for s in states[:-1])
        lines = [header.rstrip(), "-" * (width + 1) + "+" + "-" * (len(header) - width - 2)]
        for i in range(1, len(raw)):
            row = []
            for j in range(i):
                pair = frozenset({raw[i], raw[j]})
                row.append(str(marks[pair]).ljust(cell) if pair in marks else "=".ljust(cell))
            lines.append((states[i].ljust(width) + " | " + " ".join(row)).rstrip())
        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    # Item 30: equivalence classes (Moore's partition refinement)
    # ------------------------------------------------------------------ #
    def refinement_steps(self) -> List[List[FrozenSet[State]]]:
        """
        Successive partitions of Moore's algorithm (item 30).

        ``P0 = {F, Q \\ F}``; ``P(k+1)`` splits each block according to the
        blocks reached by each letter; stop when the partition is stable.
        The stable partition is the Nerode equivalence on the states.

        Returns
        -------
        list of partitions
            Each partition is a list of blocks (frozensets), sorted.

        Complexity
        ----------
        O(|Q|² · |Σ|) (at most |Q| rounds of O(|Q| · |Σ|)).
        """
        dfa, sink = self._completed_dfa()
        finals = frozenset(dfa.final_states)
        block = {q: (q in finals) for q in dfa.states}
        steps = []
        while True:
            partition = _partition_from(block)
            steps.append(partition)
            signature = {
                q: (block[q],) + tuple(block[dfa.transitions[q][a]] for a in self._alphabet())
                for q in dfa.states
            }
            ids = {sig: i for i, sig in enumerate(sorted(set(signature.values()), key=repr))}
            new_block = {q: ids[signature[q]] for q in dfa.states}
            if len(set(new_block.values())) == len(set(block.values())):
                break
            block = new_block
        if sink is not None:
            steps = [[b - {sink} for b in p if b - {sink}] for p in steps]
        return steps

    def equivalence_classes(self) -> List[FrozenSet[State]]:
        """
        Classes of the Nerode equivalence on the states (item 30): two
        states are equivalent iff no word distinguishes them.

        Complexity
        ----------
        O(|Q|² · |Σ|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'A', 'B', 'C'}, input_symbols={'a'},
        ...     transitions={'A': {'a': 'B'}, 'B': {'a': 'C'}, 'C': {'a': 'C'}},
        ...     initial_state='A', final_states={'B', 'C'})
        >>> [sorted(c) for c in d.equivalence_classes()]
        [['A'], ['B', 'C']]
        """
        return self.refinement_steps()[-1]

    def is_minimal(self) -> bool:
        """
        True if the automaton is a minimal DFA (item 31): deterministic,
        every state accessible, and every equivalence class a singleton
        (for a partial DFA, its implicit sink counts as a state).

        Complexity
        ----------
        O(|Q|² · |Σ|).
        """
        if not self.is_deterministic():
            return False
        if self.accessible_states() != frozenset(self.states):
            return False
        dfa, _ = self._completed_dfa()
        classes = _MinimizationCore(dfa).classes()
        return len(classes) == len(dfa.states)

    # ------------------------------------------------------------------ #
    # Item 32: minimisation
    # ------------------------------------------------------------------ #
    def minimize(self, keep_original_names: bool = False) -> Any:
        """
        Minimal DFA (item 32): the accessible part is kept, the equivalent
        states (Moore's stable partition) are merged.

        Parameters
        ----------
        keep_original_names : bool, default False
            ``False``: each state is named by its class (a frozenset of
            original states). ``True``: each state is named by the smallest
            original state of its class.

        Returns
        -------
        ExtendedDFA
            Complete if ``self`` is complete, partial otherwise.

        Complexity
        ----------
        O(|Q|² · |Σ|) (plus the determinisation for an NFA).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'A', 'B', 'C'}, input_symbols={'a'},
        ...     transitions={'A': {'a': 'B'}, 'B': {'a': 'C'}, 'C': {'a': 'C'}},
        ...     initial_state='A', final_states={'B', 'C'})
        >>> m = d.minimize(keep_original_names=True)
        >>> sorted(m.states), m.transitions['B']['a']
        (['A', 'B'], 'B')
        """
        dfa = self.determinize()
        dfa = dfa.induced_subautomaton(dfa.accessible_states())
        was_complete = dfa.is_complete()
        if was_complete:
            completed, sink = dfa, None
        else:  # implicit sink made explicit, removed again at the end
            sink = fresh_state(dfa.states, "⊥")
            completed = dfa.complete(sink)
        classes = _MinimizationCore(completed).classes()
        class_of = {q: c for c in classes for q in c}

        def name(c: FrozenSet[State]) -> Any:
            real = c - {sink}
            if keep_original_names:
                return sorted_states(real)[0] if real else sink
            return frozenset(real) if real else frozenset({sink})

        sink_class = class_of[sink] if sink is not None else None
        initial_class = class_of[completed.initial_state]
        kept = [c for c in classes if c != sink_class or c == initial_class]
        table: Dict[Any, Dict[str, Any]] = {}
        for c in kept:
            q = sorted_states(c)[0]
            table[name(c)] = {}
            for a in self._alphabet():
                target = class_of[completed.transitions[q][a]]
                if target == sink_class and sink_class != initial_class:
                    continue
                table[name(c)][a] = name(target)
        finals = [name(c) for c in kept if c & frozenset(completed.final_states)]
        return self._new_dfa(table, self.input_symbols, table, name(initial_class), finals)

    def brzozowski_minimize(self) -> Any:
        """
        Brzozowski's minimisation (item 50):
        ``det(rev(det(rev(A))))`` is the minimal (partial) DFA of L(A).

        Why it works: determinising the reverse of an automaton whose
        states are all *co-accessible* yields an automaton whose states are
        pairwise distinguishable. States are renamed ``q0, q1, ...``.

        Complexity
        ----------
        Exponential in the worst case (two subset constructions), but very
        simple and often efficient in practice.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA.from_regex('(a|b)*abb', input_symbols={'a', 'b'})
        >>> len(n.brzozowski_minimize().states)
        4
        """
        once = _determinize_reverse(self)
        return _determinize_reverse(once).rename_states()


def _determinize_reverse(automaton: Any) -> Any:
    """
    det(rev(A)) computed directly: the reverse automaton has *several*
    initial states (the final states of A), so the subset construction
    starts from that set. (Adding a new initial state with epsilon
    transitions, as ``reverse()`` does, would create an extra subset and
    break Brzozowski's theorem.)
    """
    backward: Dict[State, Dict[str, set]] = {q: {} for q in automaton.states}
    for p, q, a in automaton.iter_transitions():
        backward[q].setdefault(a, set()).add(p)
    delta = {q: {a: frozenset(t) for a, t in m.items()} for q, m in backward.items()}
    start = automaton._closure_with(delta, automaton.final_states)
    table: Dict[FrozenSet[State], Dict[str, FrozenSet[State]]] = {}
    todo = [start]
    seen = {start}
    while todo:
        S = todo.pop()
        table[S] = {}
        for a in sorted(automaton.input_symbols):
            T = automaton._step(delta, S, a)
            if T:
                table[S][a] = T
                if T not in seen:
                    seen.add(T)
                    todo.append(T)
    finals = [S for S in table if automaton.initial_state in S]
    return automaton._new_dfa(table, automaton.input_symbols, table, start, finals)


class _MinimizationCore:
    """Moore's refinement on a complete DFA (no sink handling)."""

    def __init__(self, dfa: Any) -> None:
        self.dfa = dfa

    def classes(self) -> List[FrozenSet[State]]:
        dfa = self.dfa
        alphabet = sorted(dfa.input_symbols)
        finals = frozenset(dfa.final_states)
        block = {q: int(q in finals) for q in dfa.states}
        while True:
            signature = {
                q: (block[q],) + tuple(block[dfa.transitions[q][a]] for a in alphabet)
                for q in dfa.states
            }
            ids = {s: i for i, s in enumerate(sorted(set(signature.values())))}
            new_block = {q: ids[signature[q]] for q in dfa.states}
            if len(set(new_block.values())) == len(set(block.values())):
                return _partition_from(new_block)
            block = new_block


def _partition_from(block: Dict[State, Any]) -> List[FrozenSet[State]]:
    """Group the states by block identifier; blocks sorted by first state."""
    groups: Dict[Any, set] = {}
    for q, b in block.items():
        groups.setdefault(b, set()).add(q)
    return sorted((frozenset(g) for g in groups.values()),
                  key=lambda g: str(sorted_states(g)[0]))
