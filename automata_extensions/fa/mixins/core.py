"""
CoreMixin: the foundations shared by every other mixin.

automata-lib stores transitions differently for each class:

* ``DFA``  : ``{state: {symbol: state}}`` (possibly partial);
* ``NFA``  : ``{state: {symbol: {states}}}`` with ``''`` for epsilon;
* ``GNFA`` : ``{state: {state: regex or None}}``.

To write each algorithm **once** at the ``FA`` level (project requirement),
this mixin exposes a single *normalised view* of the transition relation::

    delta[p][a] = frozenset of states reached from p by reading a

where ``a`` may be ``''`` (epsilon). Every other mixin relies on it.
It also provides the builders used to return *new* automata (no method ever
modifies ``self``: automata are immutable).
"""

from __future__ import annotations

from typing import (
    AbstractSet,
    Any,
    Dict,
    FrozenSet,
    Hashable,
    Iterable,
    List,
    Mapping,
    Tuple,
)

from automata.fa.dfa import DFA
from automata.fa.gnfa import GNFA

from ...utils.ordering import EPSILON, sorted_states

State = Hashable
Delta = Dict[State, Dict[str, FrozenSet[State]]]


class CoreMixin:
    """Normalised view of the transitions + builders of new automata."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Introspection helpers
    # ------------------------------------------------------------------ #
    def _is_dfa(self) -> bool:
        """True if the object is a (possibly partial) DFA."""
        return isinstance(self, DFA)

    def _is_gnfa(self) -> bool:
        """True if the object is a GNFA (transitions labelled by regexes)."""
        return isinstance(self, GNFA)

    def _require_word_automaton(self, method: str) -> None:
        """Raise a clear error for word-based algorithms called on a GNFA."""
        if self._is_gnfa():
            raise TypeError(
                f"{method}() reads words symbol by symbol and is not defined "
                "for a GNFA (its transitions are regular expressions)."
            )

    @property
    def input_parameters(self) -> Dict[str, Any]:
        """
        Public constructor parameters of the automaton.

        automata-lib computes this dictionary from ``self.__slots__``, which
        on a class built from mixins resolves to the (empty) ``__slots__`` of
        the first mixin. We therefore collect ``__slots__`` along the whole
        MRO; this is what makes ``copy()``, ``repr()`` and pickling work on
        the extended classes.

        Complexity
        ----------
        O(size of the MRO).
        """
        names: List[str] = []
        for klass in type(self).__mro__:
            for name in getattr(klass, "__slots__", ()):
                if not name.startswith("_") and name not in names:
                    names.append(name)
        return {name: getattr(self, name) for name in names}

    # ------------------------------------------------------------------ #
    # Normalised transition relation
    # ------------------------------------------------------------------ #
    def _delta(self) -> Delta:
        """
        Normalised transition relation ``delta[p][a] -> frozenset``.

        Every state is a key, even without outgoing transitions.

        Complexity
        ----------
        O(|Q| + |E|) where E is the set of transitions.
        """
        delta: Dict[State, Dict[str, set]] = {q: {} for q in self.states}
        for source, target, symbol in self.iter_transitions():
            delta[source].setdefault(symbol, set()).add(target)
        return {
            q: {a: frozenset(targets) for a, targets in paths.items()}
            for q, paths in delta.items()
        }

    def _edges(self) -> List[Tuple[State, str, State]]:
        """
        Sorted list of the transitions ``(source, symbol, target)``.

        Complexity
        ----------
        O(|E| log |E|).
        """
        edges = [(p, a, q) for p, q, a in self.iter_transitions()]
        return sorted(edges, key=lambda e: (str(e[0]), e[1], str(e[2])))

    def _alphabet(self) -> List[str]:
        """Sorted list of the input symbols (epsilon excluded)."""
        return sorted(self.input_symbols)

    def _has_epsilon(self) -> bool:
        """True if at least one epsilon transition exists."""
        return any(a == EPSILON for _, _, a in self.iter_transitions())

    # ------------------------------------------------------------------ #
    # Epsilon closure (item 34) -- needed by almost every word algorithm
    # ------------------------------------------------------------------ #
    def epsilon_closure(self, states: Any) -> FrozenSet[State]:
        """
        Epsilon closure of a state or of a set of states.

        The closure contains the given states and every state reachable from
        them using only epsilon transitions (depth-first search). For a DFA
        it is the set itself.

        Parameters
        ----------
        states : state or iterable of states
            A single state, or a set/frozenset/list of states.

        Returns
        -------
        frozenset
            The epsilon closure.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA(states={'p', 'q', 'r'}, input_symbols={'a'},
        ...     transitions={'p': {'': {'q'}}, 'q': {'': {'r'}}, 'r': {}},
        ...     initial_state='p', final_states={'r'})
        >>> sorted(n.epsilon_closure('p'))
        ['p', 'q', 'r']
        """
        try:  # a state may itself be a tuple or a frozenset
            is_single_state = states in self.states
        except TypeError:  # unhashable (list, set): a collection of states
            is_single_state = False
        start = {states} if is_single_state else set(states)
        unknown = start - set(self.states)
        if unknown:
            raise ValueError(f"unknown state(s): {sorted_states(unknown)}")
        delta = self._delta()
        closure = set(start)
        stack = list(start)
        while stack:
            q = stack.pop()
            for r in delta[q].get(EPSILON, ()):
                if r not in closure:
                    closure.add(r)
                    stack.append(r)
        return frozenset(closure)

    def _step(
        self, delta: Delta, current: AbstractSet[State], symbol: str
    ) -> FrozenSet[State]:
        """
        One step of the subset simulation: states reached from ``current``
        by reading ``symbol``, epsilon-closed. ``current`` must be closed.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        reached = set()
        for q in current:
            reached |= delta[q].get(symbol, frozenset())
        return self._closure_with(delta, reached)

    @staticmethod
    def _closure_with(delta: Delta, states: Iterable[State]) -> FrozenSet[State]:
        """Epsilon closure computed from an already built ``delta``."""
        closure = set(states)
        stack = list(closure)
        while stack:
            q = stack.pop()
            for r in delta[q].get(EPSILON, ()):
                if r not in closure:
                    closure.add(r)
                    stack.append(r)
        return frozenset(closure)

    # ------------------------------------------------------------------ #
    # Builders (lazy imports avoid circular imports)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _new_dfa(
        states: Iterable[State],
        input_symbols: Iterable[str],
        transitions: Mapping[State, Mapping[str, State]],
        initial_state: State,
        final_states: Iterable[State],
    ) -> Any:
        """
        Build an ``ExtendedDFA``; ``allow_partial`` is set automatically when
        some transition is missing.
        """
        from ..dfa import ExtendedDFA

        states = frozenset(states)
        input_symbols = frozenset(input_symbols)
        table = {q: dict(transitions.get(q, {})) for q in states}
        partial = any(a not in table[q] for q in states for a in input_symbols)
        return ExtendedDFA(
            states=states,
            input_symbols=input_symbols,
            transitions=table,
            initial_state=initial_state,
            final_states=frozenset(final_states),
            allow_partial=partial,
        )

    @staticmethod
    def _new_nfa(
        states: Iterable[State],
        input_symbols: Iterable[str],
        transitions: Mapping[State, Mapping[str, Iterable[State]]],
        initial_state: State,
        final_states: Iterable[State],
    ) -> Any:
        """Build an ``ExtendedNFA`` (empty target sets are dropped)."""
        from ..nfa import ExtendedNFA

        states = frozenset(states)
        table = {
            q: {
                a: frozenset(targets)
                for a, targets in transitions.get(q, {}).items()
                if targets
            }
            for q in states
        }
        return ExtendedNFA(
            states=states,
            input_symbols=frozenset(input_symbols),
            transitions=table,
            initial_state=initial_state,
            final_states=frozenset(final_states),
        )

    def _as_nfa(self) -> Any:
        """
        The same automaton seen as an ``ExtendedNFA`` (identity for an NFA).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_word_automaton("_as_nfa")
        return self._new_nfa(
            self.states,
            self.input_symbols,
            self._delta(),
            self.initial_state,
            self.final_states,
        )
