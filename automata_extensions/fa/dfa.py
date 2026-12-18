"""ExtendedDFA: automata-lib's DFA + every algorithm of the extension."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from automata.fa.dfa import DFA

from .base import ExtendedFA


class ExtendedDFA(ExtendedFA, DFA):
    """
    Deterministic finite automaton with all the extension's methods.

    It is built exactly like an automata-lib ``DFA`` (same keyword
    arguments, including ``allow_partial``), and every method of ``DFA``
    remains available.

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedDFA
    >>> d = ExtendedDFA(
    ...     states={'q0', 'q1', 'q2'}, input_symbols={'a', 'b'},
    ...     transitions={'q0': {'a': 'q1'}, 'q1': {'b': 'q2'}, 'q2': {'a': 'q2'}},
    ...     initial_state='q0', final_states={'q2'}, allow_partial=True)
    >>> sorted(d.accessible_states())
    ['q0', 'q1', 'q2']
    """

    __slots__ = ()

    @classmethod
    def from_regex(cls, regex: str, input_symbols: Optional[Iterable[str]] = None,
                   minimal: bool = True) -> Any:
        """
        DFA of a regular expression (automata-lib syntax): Thompson's NFA
        of automata-lib, subset construction, then minimisation.

        Parameters
        ----------
        regex : str
            The expression, e.g. ``'(a|b)*abb'``.
        input_symbols : iterable of str, optional
            Alphabet (default: the letters of the expression).
        minimal : bool, default True
            Minimise the result (states renamed ``q0, q1, ...``).

        Returns
        -------
        ExtendedDFA

        Complexity
        ----------
        Exponential in the worst case (subset construction).

        Examples
        --------
        >>> d = ExtendedDFA.from_regex('(a|b)*abb')
        >>> len(d.states), d.accepts('aabb')
        (4, True)
        """
        from .nfa import ExtendedNFA

        nfa = ExtendedNFA.from_regex(regex, input_symbols=input_symbols)
        dfa = nfa.determinize()
        if minimal:
            dfa = dfa.minimize()
        return dfa.rename_states()
