"""
SCCMixin: strongly connected components and cycles.

Items of the specification: 10 (SCC, Tarjan and Kosaraju), 11 (cycle
detection), 12 (cycle reachable from a state), 13 (empty language),
14 (infinite language).
"""

from __future__ import annotations

from typing import Dict, FrozenSet, Hashable, List, Optional, Set

from ...utils.ordering import sorted_states

State = Hashable

WHITE, GREY, BLACK = 0, 1, 2  # colours of the DFS used for cycle detection


class SCCMixin:
    """Strongly connected components, cycles, emptiness and finiteness."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Strongly connected components
    # ------------------------------------------------------------------ #
    def strongly_connected_components(
        self, algorithm: str = "tarjan"
    ) -> List[FrozenSet[State]]:
        """
        Strongly connected components of the transition graph (item 10).

        Two states are in the same component when each one can be reached
        from the other.

        Parameters
        ----------
        algorithm : {'tarjan', 'kosaraju'}, default 'tarjan'
            * ``'tarjan'``: a single DFS with ``index``/``lowlink`` numbers;
            * ``'kosaraju'``: a DFS computing finishing times, then a DFS on
              the reversed graph in decreasing finishing time.

        Returns
        -------
        list of frozenset
            The components, sorted by their smallest state (deterministic).

        Complexity
        ----------
        O(|Q| + |E|) for both algorithms.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1', '2'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '0'}, '2': {'a': '2'}},
        ...     initial_state='0', final_states={'1'})
        >>> d.strongly_connected_components() == d.strongly_connected_components('kosaraju')
        True
        >>> [sorted(c) for c in d.strongly_connected_components()]
        [['0', '1'], ['2']]
        """
        if algorithm == "tarjan":
            components = self._tarjan()
        elif algorithm == "kosaraju":
            components = self._kosaraju()
        else:
            raise ValueError("algorithm must be 'tarjan' or 'kosaraju'")
        return sorted(components, key=lambda c: str(sorted_states(c)[0]))

    def _tarjan(self) -> List[FrozenSet[State]]:
        """Tarjan's algorithm (iterative, to avoid Python's recursion limit)."""
        succ = self._successor_map()
        index: Dict[State, int] = {}
        lowlink: Dict[State, int] = {}
        on_stack: Set[State] = set()
        stack: List[State] = []
        components: List[FrozenSet[State]] = []
        counter = 0

        for root in sorted_states(self.states):
            if root in index:
                continue
            # each frame: (state, iterator over its successors)
            index[root] = lowlink[root] = counter
            counter += 1
            stack.append(root)
            on_stack.add(root)
            work = [(root, iter(succ[root]))]
            while work:
                q, children = work[-1]
                advanced = False
                for r in children:
                    if r not in index:
                        index[r] = lowlink[r] = counter
                        counter += 1
                        stack.append(r)
                        on_stack.add(r)
                        work.append((r, iter(succ[r])))
                        advanced = True
                        break
                    if r in on_stack:
                        lowlink[q] = min(lowlink[q], index[r])
                if advanced:
                    continue
                work.pop()
                if work:  # propagate lowlink to the parent
                    parent = work[-1][0]
                    lowlink[parent] = min(lowlink[parent], lowlink[q])
                if lowlink[q] == index[q]:  # q is the root of a component
                    component = set()
                    while True:
                        r = stack.pop()
                        on_stack.discard(r)
                        component.add(r)
                        if r == q:
                            break
                    components.append(frozenset(component))
        return components

    def _kosaraju(self) -> List[FrozenSet[State]]:
        """Kosaraju's algorithm (two passes of DFS)."""
        succ = self._successor_map()
        pred = self._predecessor_map()
        visited: Set[State] = set()
        finish_order: List[State] = []

        for root in sorted_states(self.states):
            if root in visited:
                continue
            visited.add(root)
            work = [(root, iter(succ[root]))]
            while work:
                q, children = work[-1]
                for r in children:
                    if r not in visited:
                        visited.add(r)
                        work.append((r, iter(succ[r])))
                        break
                else:
                    work.pop()
                    finish_order.append(q)

        assigned: Set[State] = set()
        components: List[FrozenSet[State]] = []
        for root in reversed(finish_order):
            if root in assigned:
                continue
            component = {root}
            assigned.add(root)
            stack = [root]
            while stack:
                q = stack.pop()
                for p in pred[q]:
                    if p not in assigned:
                        assigned.add(p)
                        component.add(p)
                        stack.append(p)
            components.append(frozenset(component))
        return components

    def is_strongly_connected(self) -> bool:
        """
        True if the transition graph has a single strongly connected
        component.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return len(self.strongly_connected_components()) == 1

    # ------------------------------------------------------------------ #
    # Cycles
    # ------------------------------------------------------------------ #
    def _find_cycle(self, roots: List[State], allowed: Optional[Set[State]] = None
                    ) -> Optional[List[State]]:
        """
        Coloured DFS (white / grey / black). A transition towards a grey
        state (a state on the current DFS path) is a *back edge*: it closes
        a cycle. Returns the cycle as a list of states, or None.
        """
        succ = self._successor_map()
        colour = {q: WHITE for q in self.states}
        parent: Dict[State, State] = {}
        for root in roots:
            if colour[root] != WHITE or (allowed is not None and root not in allowed):
                continue
            colour[root] = GREY
            work = [(root, iter(succ[root]))]
            while work:
                q, children = work[-1]
                for r in children:
                    if allowed is not None and r not in allowed:
                        continue
                    if colour[r] == GREY:  # back edge q -> r
                        cycle = [q]
                        while cycle[-1] != r:
                            cycle.append(parent[cycle[-1]])
                        cycle.reverse()
                        return cycle + [r]
                    if colour[r] == WHITE:
                        colour[r] = GREY
                        parent[r] = q
                        work.append((r, iter(succ[r])))
                        break
                else:
                    colour[q] = BLACK
                    work.pop()
        return None

    def has_cycle(self) -> bool:
        """
        True if the transition graph contains a cycle (item 11), detected by
        a back edge during a depth-first search. A self-loop is a cycle.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return self._find_cycle(sorted_states(self.states)) is not None

    def has_cycle_from(self, state: State) -> bool:
        """
        True if a cycle can be reached from ``state`` (item 12): the DFS is
        restricted to the sub-graph reachable from ``state``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._check_state(state)
        return self._find_cycle([state]) is not None

    def find_cycle(self, state: Optional[State] = None) -> Optional[List[State]]:
        """
        A cycle ``[q0, q1, ..., q0]`` reachable from ``state`` (from any
        state if ``state`` is None), or None. Useful to *show* the cycle.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        roots = sorted_states(self.states) if state is None else [state]
        return self._find_cycle(roots)

    # ------------------------------------------------------------------ #
    # Decision problems
    # ------------------------------------------------------------------ #
    def is_empty(self) -> bool:
        """
        Emptiness problem (item 13): the language is empty iff no accessible
        state is final.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '0'}, '1': {'a': '1'}},
        ...     initial_state='0', final_states={'1'})
        >>> d.is_empty()
        True
        """
        return not (self.accessible_states() & frozenset(self.final_states))

    def is_infinite(self) -> bool:
        """
        Infiniteness problem (item 14): the language is infinite iff the
        trimmed automaton (useful states only) contains a cycle that reads
        at least one letter.

        Epsilon-only cycles do not create infinitely many words; they are
        removed beforehand.

        Complexity
        ----------
        O(|Q| + |E|) for a DFA, plus the epsilon removal for an NFA.
        """
        automaton = self
        if not self._is_dfa() and self._has_epsilon():
            automaton = self.remove_epsilon_transitions()
        useful = set(automaton.useful_states())
        if not useful:
            return False
        return automaton._find_cycle(sorted_states(useful), allowed=useful) is not None

    def is_finite(self) -> bool:
        """
        True if the language is finite (negation of :meth:`is_infinite`).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return not self.is_infinite()
