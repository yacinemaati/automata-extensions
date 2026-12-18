"""
TraversalMixin: graph traversals of the transition graph.

The automaton is seen as a directed graph whose vertices are the states and
whose arcs are the transitions (labels, including epsilon, are ignored).

Items of the specification: 1 (DFS iterative and recursive), 2 (BFS),
17 (states reachable from a state), 18 (predecessors of a state).

Neighbours are always explored in sorted order, so traversal orders are
deterministic and can be checked in tests or shown in class.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, FrozenSet, Hashable, List, Optional, Set

from ...utils.ordering import sorted_states

State = Hashable


class TraversalMixin:
    """DFS, BFS, successors, predecessors, reachable states."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Adjacency
    # ------------------------------------------------------------------ #
    def _successor_map(self) -> Dict[State, List[State]]:
        """Sorted list of direct successors of each state."""
        succ: Dict[State, Set[State]] = {q: set() for q in self.states}
        for p, q, _ in self.iter_transitions():
            succ[p].add(q)
        return {q: sorted_states(s) for q, s in succ.items()}

    def _predecessor_map(self) -> Dict[State, List[State]]:
        """Sorted list of direct predecessors of each state."""
        pred: Dict[State, Set[State]] = {q: set() for q in self.states}
        for p, q, _ in self.iter_transitions():
            pred[q].add(p)
        return {q: sorted_states(s) for q, s in pred.items()}

    def _check_state(self, state: Any) -> None:
        if state not in self.states:
            raise ValueError(f"{state!r} is not a state of the automaton")

    def successor_states(self, state: State) -> FrozenSet[State]:
        """
        Direct successors of ``state`` (whatever the symbol).

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '1'}},
        ...     initial_state='0', final_states={'1'})
        >>> sorted(d.successor_states('0'))
        ['1']
        """
        self._check_state(state)
        return frozenset(self._successor_map()[state])

    def predecessor_states(
        self, state: State, transitive: bool = False
    ) -> FrozenSet[State]:
        """
        Predecessors of ``state`` (item 18).

        Parameters
        ----------
        state : state
            The target state.
        transitive : bool, default False
            If ``False``, only the direct predecessors (one transition).
            If ``True``, every state from which ``state`` can be reached by a
            path of length >= 1 (backward traversal of the transitions).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._check_state(state)
        pred = self._predecessor_map()
        if not transitive:
            return frozenset(pred[state])
        seen: Set[State] = set()
        stack = list(pred[state])
        while stack:
            q = stack.pop()
            if q not in seen:
                seen.add(q)
                stack.extend(pred[q])
        return frozenset(seen)

    # ------------------------------------------------------------------ #
    # Traversals
    # ------------------------------------------------------------------ #
    def dfs(
        self, start: Optional[State] = None, recursive: bool = False
    ) -> List[State]:
        """
        Depth-first search (item 1), from the initial state by default.

        Parameters
        ----------
        start : state, optional
            Starting state (default: the initial state).
        recursive : bool, default False
            ``False``: iterative version with an explicit stack.
            ``True``: recursive version (the call stack plays the role of
            the explicit stack). Both return the same order.

        Returns
        -------
        list
            States in the order in which they are first visited (preorder).

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1', '2'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '2'}, '1': {'a': '2', 'b': '1'},
        ...                  '2': {'a': '2', 'b': '2'}},
        ...     initial_state='0', final_states={'2'})
        >>> d.dfs(), d.dfs(recursive=True)
        (['0', '1', '2'], ['0', '1', '2'])
        """
        start = self.initial_state if start is None else start
        self._check_state(start)
        succ = self._successor_map()
        order: List[State] = []
        visited: Set[State] = set()

        if recursive:
            def visit(q: State) -> None:
                visited.add(q)
                order.append(q)
                for r in succ[q]:
                    if r not in visited:
                        visit(r)

            visit(start)
            return order

        stack = [start]
        while stack:
            q = stack.pop()
            if q in visited:
                continue
            visited.add(q)
            order.append(q)
            # push in reverse order so that the smallest successor is
            # explored first, like the recursive version
            for r in reversed(succ[q]):
                if r not in visited:
                    stack.append(r)
        return order

    def bfs(self, start: Optional[State] = None) -> List[State]:
        """
        Breadth-first search (item 2): exploration level by level with a
        FIFO queue, from the initial state by default.

        Returns
        -------
        list
            States in the order in which they are discovered.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        start = self.initial_state if start is None else start
        self._check_state(start)
        succ = self._successor_map()
        order = [start]
        seen = {start}
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for r in succ[q]:
                if r not in seen:
                    seen.add(r)
                    order.append(r)
                    queue.append(r)
        return order

    def bfs_levels(self, start: Optional[State] = None) -> Dict[State, int]:
        """
        Distance (number of transitions) from ``start`` to every reachable
        state, computed by BFS.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        start = self.initial_state if start is None else start
        self._check_state(start)
        succ = self._successor_map()
        level = {start: 0}
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for r in succ[q]:
                if r not in level:
                    level[r] = level[q] + 1
                    queue.append(r)
        return level

    def reachable_states(self, state: State) -> FrozenSet[State]:
        """
        States reachable from ``state`` (item 17), ``state`` included
        (path of length 0).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return frozenset(self.dfs(state))
