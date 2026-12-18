"""ExtendedNFA: automata-lib's NFA + every algorithm of the extension."""

from __future__ import annotations

from typing import Any, Iterable, Optional

from automata.fa.nfa import NFA

from .base import ExtendedFA


class ExtendedNFA(ExtendedFA, NFA):
    """
    Non-deterministic finite automaton (epsilon transitions written ``''``)
    with all the extension's methods.

    automata-lib's methods (``from_regex``, ``union``, ``concatenate``,
    ``kleene_star``, ``shuffle_product``, ``left_quotient``, ...) remain
    available and return ``ExtendedNFA`` objects.

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedNFA
    >>> n = ExtendedNFA(states={'p', 'q', 'r'}, input_symbols={'a', 'b'},
    ...     transitions={'p': {'a': {'p', 'q'}, '': {'r'}}, 'q': {'b': {'q'}}, 'r': {'a': {'r'}}},
    ...     initial_state='p', final_states={'q', 'r'})
    >>> sorted(n.epsilon_closure('p'))
    ['p', 'r']
    """

    __slots__ = ()

    @classmethod
    def from_regex_thompson(cls, regex: str,
                            input_symbols: Optional[Iterable[str]] = None) -> Any:
        """
        Thompson's construction (item 51), our own implementation (states
        are integers, every step follows the textbook). See
        :func:`automata_extensions.regex.thompson`.

        Complexity
        ----------
        O(|regex|).

        Examples
        --------
        >>> n = ExtendedNFA.from_regex_thompson('a*b')
        >>> n.accepts('aab'), n.accepts('ba')
        (True, False)
        """
        from ..regex.thompson import thompson

        return thompson(regex, input_symbols or ())

    @classmethod
    def from_grammar(cls, grammar: Any) -> Any:
        """
        NFA of a regular grammar (item 55): see
        :meth:`automata_extensions.grammar.Grammar.to_nfa`.
        """
        from ..grammar import Grammar

        if isinstance(grammar, str):
            grammar = Grammar.from_string(grammar)
        return grammar.to_nfa()

    @classmethod
    def from_grammar_string(cls, text: str) -> Any:
        """
        NFA of a grammar given as text (one rule per line, compact notation
        ``S -> abS | b`` accepted).

        Examples
        --------
        >>> a = ExtendedNFA.from_grammar_string("S -> abS | bcS | bbS | a | b")
        >>> a.accepts("bcbba"), a.accepts("bcbbc")
        (True, False)
        """
        return cls.from_grammar(text)
