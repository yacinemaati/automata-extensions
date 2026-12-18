"""
SimulationMixin: word recognition and detailed execution traces.

Items of the specification: 15 (recognition of a word) and 16 (execution
trace: sequence of states for a DFA, sequence of *sets* of active states for
an NFA, epsilon closures included).

Example of the wished-for API (project statement, §2.3)::

    >>> print(dfa.run("abba"))          # doctest: +SKIP
    q0 → q1 → q4 → q2 → accept
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, FrozenSet, Hashable, List, Tuple

from ...utils.ordering import state_label

State = Hashable


@dataclass(frozen=True)
class RunStep:
    """
    One step of an execution.

    Attributes
    ----------
    symbol : str or None
        The symbol read to reach this step (``None`` for the starting step).
    states : frozenset
        The active states after reading ``symbol`` (a singleton for a DFA,
        empty when the automaton is blocked).
    """

    symbol: Any
    states: FrozenSet[State]


@dataclass(frozen=True)
class RunTrace:
    """
    Result of :meth:`SimulationMixin.run`: the whole execution of a word.

    ``str(trace)`` gives the compact form ``q0 → q1 → q2 → accept``;
    :meth:`table` gives a detailed step-by-step table.
    """

    word: str
    steps: Tuple[RunStep, ...]
    accepted: bool
    deterministic: bool = field(default=True)

    def _label(self, states: FrozenSet[State]) -> str:
        if not states:
            return "⊥"  # blocked: no active state
        if self.deterministic:
            return state_label(next(iter(states)))
        return state_label(frozenset(states))

    @property
    def path(self) -> List[Any]:
        """List of visited states (DFA) or sets of states (NFA)."""
        if self.deterministic:
            return [next(iter(s.states)) if s.states else None for s in self.steps]
        return [s.states for s in self.steps]

    def __str__(self) -> str:
        parts = [self._label(step.states) for step in self.steps]
        parts.append("accept" if self.accepted else "reject")
        return " → ".join(parts)

    def table(self) -> str:
        """
        Multi-line table: step number, symbol read, active state(s).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '0'}},
        ...     initial_state='0', final_states={'0'})
        >>> print(d.run('aa').table())
        step | read | state(s)
        -----+------+---------
           0 |      | 0
           1 |  a   | 1
           2 |  a   | 0
        => accept
        """
        lines = ["step | read | state(s)", "-----+------+---------"]
        for i, step in enumerate(self.steps):
            symbol = "" if step.symbol is None else step.symbol
            lines.append(f"{i:>4} | {symbol:^4} | {self._label(step.states)}")
        lines.append("=> accept" if self.accepted else "=> reject")
        return "\n".join(lines)


class SimulationMixin:
    """Recognition of words and execution traces."""

    __slots__ = ()

    def run(self, word: str) -> RunTrace:
        """
        Execute the automaton on ``word`` and return the full trace (item 16).

        * DFA: one state per step; if a transition is missing (partial DFA)
          the automaton is blocked (``⊥``) and the word is rejected;
        * NFA: the set of active states after each symbol, epsilon closures
          included (subset simulation, no determinisation needed).

        Parameters
        ----------
        word : str
            The word to read (each character is a symbol).

        Returns
        -------
        RunTrace
            ``str(trace)`` → ``q0 → q1 → ... → accept``.

        Complexity
        ----------
        DFA: O(|w|). NFA: O(|w| · (|Q| + |E|)).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'q0', 'q1'}, input_symbols={'a', 'b'},
        ...     transitions={'q0': {'a': 'q1', 'b': 'q0'}, 'q1': {'a': 'q0', 'b': 'q1'}},
        ...     initial_state='q0', final_states={'q1'})
        >>> print(d.run('abba'))
        q0 → q1 → q1 → q1 → q0 → reject
        """
        self._require_word_automaton("run")
        unknown = set(word) - set(self.input_symbols)
        if unknown:
            raise ValueError(f"symbols {sorted(unknown)} are not in the alphabet")
        delta = self._delta()
        finals = frozenset(self.final_states)
        current = self._closure_with(delta, [self.initial_state])
        steps = [RunStep(None, current)]
        for symbol in word:
            current = self._step(delta, current, symbol)
            steps.append(RunStep(symbol, current))
        return RunTrace(
            word=word,
            steps=tuple(steps),
            accepted=bool(current & finals),
            deterministic=self._is_dfa(),
        )

    def accepts(self, word: str) -> bool:
        """
        Word recognition (item 15), by simulation of the automaton.

        Works for DFA (partial or complete) and for NFA with epsilon
        transitions. Equivalent to automata-lib's ``accepts_input`` but
        implemented independently (it raises no exception).

        Complexity
        ----------
        DFA: O(|w|). NFA: O(|w| · (|Q| + |E|)).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA.from_regex('(a|b)*abb', input_symbols={'a', 'b'})
        >>> n.accepts('aabb'), n.accepts('abab')
        (True, False)
        """
        try:
            return self.run(word).accepted
        except ValueError:
            return False

    def trace(self, word: str) -> List[Tuple[Any, Any, Any]]:
        """
        Execution of a DFA as a list of transitions ``(state, symbol, state)``
        (the representation used in many textbooks). For an NFA, the
        elements are ``(set, symbol, set)``.

        Complexity
        ----------
        Same as :meth:`run`.
        """
        steps = self.run(word).steps
        deterministic = self._is_dfa()

        def show(states: FrozenSet[State]) -> Any:
            if deterministic:
                return next(iter(states)) if states else None
            return states

        return [
            (show(steps[i - 1].states), steps[i].symbol, show(steps[i].states))
            for i in range(1, len(steps))
        ]
