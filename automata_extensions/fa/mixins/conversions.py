"""
ConversionsMixin: automaton → regular expression.

Items of the specification: 39 (state elimination on a normalised ε-NFA),
53 (DFA → regex by state elimination), 54 (DFA → regex by a system of
equations solved with Arden's lemma), plus the wrapper ``to_regex``
required by §4.2 (DFA → GNFA → regex with automata-lib).
"""

from __future__ import annotations

from itertools import permutations
from typing import Any, Dict, Hashable, List, Optional, Tuple

from automata.fa.gnfa import GNFA

from ...equations.arden import LinearSystem
from ...regex.ast import EMPTY, EPS, EmptySet, Regex, Symbol, concat, star, union
from ...utils.ordering import EPSILON, fresh_state, sorted_states, state_label

State = Hashable


class ConversionsMixin:
    """Regular expressions from automata (three methods)."""

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Wrapper around automata-lib (§4.2)
    # ------------------------------------------------------------------ #
    def to_gnfa(self) -> Any:
        """
        Generalised NFA of automata-lib (``GNFA.from_dfa`` /
        ``GNFA.from_nfa``), as an ``ExtendedGNFA``.

        Complexity
        ----------
        O(|Q|²).
        """
        from ..gnfa import ExtendedGNFA

        if self._is_gnfa():
            return self
        if self._is_dfa():
            return ExtendedGNFA.from_dfa(self)
        return ExtendedGNFA.from_nfa(self)

    def to_regex(self) -> str:
        """
        Regular expression computed by automata-lib (DFA/NFA → GNFA →
        regex): a simple wrapper, as suggested by the specification (§4.2).

        Returns
        -------
        str
            Expression in automata-lib syntax.

        Complexity
        ----------
        O(|Q|³) operations on expressions.
        """
        if self._is_gnfa():
            return GNFA.to_regex(self)
        return GNFA.to_regex(self.to_gnfa())

    # ------------------------------------------------------------------ #
    # Item 39: normalised epsilon-NFA and state elimination
    # ------------------------------------------------------------------ #
    def normalize(self) -> Any:
        """
        Normalised ε-NFA (item 39): a new initial state ``I`` without
        incoming transition (``I --ε--> old initial``) and a single new
        final state ``F`` without outgoing transition (``f --ε--> F`` for
        every old final state ``f``). The language is unchanged.

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_word_automaton("normalize")
        delta = {q: {a: set(t) for a, t in p.items()} for q, p in self._delta().items()}
        initial = fresh_state(self.states, "I")
        final = fresh_state(set(self.states) | {initial}, "F")
        delta[initial] = {EPSILON: {self.initial_state}}
        delta[final] = {}
        for q in self.final_states:
            delta[q].setdefault(EPSILON, set()).add(final)
        return self._new_nfa(delta, self.input_symbols, delta, initial, {final})

    def _elimination(self, order: Optional[List[State]] = None
                     ) -> Tuple[Regex, List[str], List[State]]:
        """Run the state elimination; return (regex, log, order used)."""
        normal = self.normalize()
        initial = normal.initial_state
        final = next(iter(normal.final_states))
        R: Dict[State, Dict[State, Regex]] = {q: {} for q in normal.states}
        for p, q, a in normal.iter_transitions():
            term = EPS if a == EPSILON else Symbol(a)
            R[p][q] = union(R[p].get(q, EMPTY), term)

        inner = [q for q in normal.states if q not in (initial, final)]
        if order is None:
            order = sorted_states(inner)
        if sorted(map(repr, order)) != sorted(map(repr, inner)):
            raise ValueError("the order must list every state of the automaton once")

        def show() -> str:
            lines = []
            for p in sorted_states(R):
                for q in sorted_states(R[p]):
                    if not isinstance(R[p][q], EmptySet):
                        label = R[p][q].pretty()
                        lines.append(f"  {state_label(p)} --[{label}]--> {state_label(q)}")
            return "\n".join(lines)

        steps = ["Normalised automaton:", show()]
        remaining = set(normal.states)
        for k in order:
            loop = star(R[k].get(k, EMPTY))
            for p in sorted_states(remaining - {k}):
                into = R[p].get(k, EMPTY)
                if isinstance(into, EmptySet):
                    continue
                for q in sorted_states(remaining - {k}):
                    out = R[k].get(q, EMPTY)
                    if isinstance(out, EmptySet):
                        continue
                    R[p][q] = union(R[p].get(q, EMPTY), concat(into, loop, out))
            remaining.discard(k)
            del R[k]
            for p in R:
                R[p].pop(k, None)
            steps.append(f"Elimination of {state_label(k)}:")
            steps.append(show())
        result = R[initial].get(final, EMPTY).simplify()
        steps.append(f"Result: {result.pretty()}")
        return result, steps, order

    def to_regex_elimination(self, order: Optional[List[State]] = None) -> str:
        """
        Regular expression by state elimination (items 39 and 53), our own
        implementation (independent of automata-lib's GNFA).

        After normalisation, the states are removed one by one; removing
        ``k`` replaces each path ``p → k → q`` by the arc
        ``p --R(p,k)·R(k,k)*·R(k,q)--> q`` (in union with ``R(p,q)``).
        When only ``I`` and ``F`` remain, the label of ``I → F`` is the
        expression.

        Parameters
        ----------
        order : list of states, optional
            Elimination order (default: sorted). Different orders give
            different (equivalent) expressions.

        Returns
        -------
        str
            Simplified expression in automata-lib syntax.

        Complexity
        ----------
        O(|Q|³) operations on expressions.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '1', 'b': '0'}},
        ...     initial_state='0', final_states={'1'})
        >>> d.to_regex_elimination()
        'b*a(a|bb*a)*'
        """
        return str(self._elimination(order)[0])

    def elimination_steps(self, order: Optional[List[State]] = None) -> str:
        """
        Every intermediate automaton of the state elimination, as text
        (to follow the algorithm step by step).
        """
        return "\n".join(self._elimination(order)[1])

    def _candidate_orders(self, exhaustive_up_to: int = 6) -> List[List[State]]:
        """
        Elimination orders to try: every permutation for small automata,
        otherwise sorted, reversed and by increasing degree.
        """
        inner = sorted_states(self.states)
        if len(inner) <= exhaustive_up_to:
            return [list(p) for p in permutations(inner)]
        degree = {q: 0 for q in inner}
        for p, q, _ in self.iter_transitions():
            degree[p] += 1
            degree[q] += 1
        return [inner, inner[::-1], sorted(inner, key=lambda q: degree[q])]

    @staticmethod
    def _shortest(candidates: List[Regex]) -> str:
        return str(min((r.simplify() for r in candidates),
                       key=lambda r: (len(str(r)), str(r))))

    def to_regex_optimum(self) -> str:
        """
        Like :meth:`to_regex_elimination`, but tries several elimination
        orders (all of them up to 6 states) and keeps the shortest
        simplified expression. No guarantee of global minimality (finding
        a shortest regular expression is PSPACE-hard).

        Complexity
        ----------
        O(k·|Q|³) for k orders (k = |Q|! for small automata).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '1', 'b': '0'}},
        ...     initial_state='0', final_states={'1'})
        >>> d.to_regex_optimum()
        '(aa*b|b)*aa*'
        """
        return self._shortest([self._elimination(o)[0] for o in self._candidate_orders()])

    def to_regex_arden_optimum(self) -> str:
        """
        Same principle as :meth:`to_regex_optimum` for the Arden method
        (several orders of resolution of the equations).

        Complexity
        ----------
        O(k·|Q|³) for k orders.
        """
        return self._shortest([self._arden_regex(o) for o in self._candidate_orders()])

    def best_regex(self) -> str:
        """
        Shortest expression among :meth:`to_regex_optimum` and
        :meth:`to_regex_arden_optimum`.

        Complexity
        ----------
        See these two methods.
        """
        return min([self.to_regex_optimum(), self.to_regex_arden_optimum()],
                   key=lambda r: (len(r), r))

    # ------------------------------------------------------------------ #
    # Item 54: system of equations + Arden
    # ------------------------------------------------------------------ #
    def equations(self) -> LinearSystem:
        """
        System of language equations of the automaton (item 58)::

            X_q = Σ_{q --a--> r} a·X_r + (ε if q is final)

        Complexity
        ----------
        O(|Q| + |E|).
        """
        self._require_word_automaton("equations")
        return LinearSystem.from_automaton(self)

    def _arden_regex(self, order: Optional[List[State]] = None) -> Regex:
        return self.equations().solve(order)[self.initial_state]

    def to_regex_arden(self, order: Optional[List[State]] = None) -> str:
        """
        Regular expression by solving the system of equations with Arden's
        lemma (item 54).

        Parameters
        ----------
        order : list of states, optional
            Elimination order of the unknowns (the initial state last).

        Returns
        -------
        str

        Complexity
        ----------
        O(|Q|³) operations on expressions.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '1', 'b': '0'}},
        ...     initial_state='0', final_states={'1'})
        >>> d.to_regex_arden()
        '(aa*b|b)*aa*'
        """
        return str(self._arden_regex(order))

    def arden_steps(self, order: Optional[List[State]] = None) -> str:
        """Readable log of the resolution of the system (Arden steps)."""
        return "\n".join(self.equations().solve_with_steps(order)[1])
