"""
The ``Language`` interface (§2.3 of the project): a regular language as a
mathematical object, independent of its representation.

A ``Language`` is stored as its **minimal complete DFA**, the canonical
representative of the language (Myhill–Nerode): two ``Language`` objects
are equal iff they denote the same set of words. It can be built from a
regular expression, an automaton, a grammar or a finite list of words, and
converted back to any of these representations.

    >>> from automata_extensions import Language
    >>> L = Language.from_regex('(a|b)*abb')
    >>> 'aabb' in L, 'abba' in L
    (True, False)
    >>> M = Language.from_words(['abb', 'b'])
    >>> M <= L, (L | M) == L, (L & M).enumerate(5)
    (False, False, ['abb'])
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, List, Optional

from .fa.dfa import ExtendedDFA
from .fa.nfa import ExtendedNFA


def _canonical(automaton: Any) -> ExtendedDFA:
    """Minimal complete DFA, states renamed q0, q1, ... (BFS order)."""
    return automaton.determinize().complete().minimize().rename_states()


class Language:
    """
    A regular language over a finite alphabet.

    Parameters
    ----------
    automaton : FA
        Any finite automaton (DFA, NFA, with or without ε-transitions,
        automata-lib or extended).

    Complexity
    ----------
    Construction: determinisation (exponential in the worst case) and
    minimisation O(|Σ|·|Q|²). Most operations are products, O(|Q1|·|Q2|·|Σ|).
    """

    __slots__ = ("dfa",)

    def __init__(self, automaton: Any) -> None:
        from .fa.mixins.relations import other_as_extended

        self.dfa: ExtendedDFA = _canonical(other_as_extended(automaton))

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #
    @classmethod
    def from_regex(cls, regex: Any, input_symbols: Optional[Iterable[str]] = None) -> "Language":
        """
        Language of a regular expression (text in automata-lib syntax, or a
        :class:`~automata_extensions.regex.Regex` AST).
        """
        from .regex import parse_regex

        r = parse_regex(regex)
        symbols = set(input_symbols or ()) | set(r.symbols())
        return cls(r.to_dfa(symbols))

    @classmethod
    def from_words(cls, words: Iterable[str], input_symbols: Optional[Iterable[str]] = None
                   ) -> "Language":
        """
        Finite language given by the list of its words (prefix-tree
        automaton, then minimisation).

        Examples
        --------
        >>> Language.from_words(['ab', 'b', '']).enumerate(3)
        ['', 'b', 'ab']
        """
        words = list(words)
        symbols = set(input_symbols or ()) | {a for w in words for a in w}
        transitions: dict = {"": {}}
        for w in words:
            for i, a in enumerate(w):
                transitions.setdefault(w[:i], {})[a] = w[:i + 1]
                transitions.setdefault(w[:i + 1], {})
        return cls(ExtendedDFA(states=set(transitions), input_symbols=symbols,
                               transitions=transitions, initial_state="",
                               final_states=set(words), allow_partial=True))

    @classmethod
    def from_grammar(cls, grammar: Any) -> "Language":
        """Language of a regular (or strongly regular) grammar."""
        from .grammar import Grammar

        if isinstance(grammar, str):
            grammar = Grammar.from_string(grammar)
        return cls(grammar.to_nfa())

    @classmethod
    def empty(cls, input_symbols: Iterable[str]) -> "Language":
        """The empty language ∅ over the given alphabet."""
        return cls(ExtendedDFA(states={"q0"}, input_symbols=set(input_symbols),
                               transitions={"q0": {}}, initial_state="q0",
                               final_states=set(), allow_partial=True))

    @classmethod
    def universal(cls, input_symbols: Iterable[str]) -> "Language":
        """Σ*, every word over the given alphabet."""
        symbols = set(input_symbols)
        return cls(ExtendedDFA(states={"q0"}, input_symbols=symbols,
                               transitions={"q0": {a: "q0" for a in symbols}},
                               initial_state="q0", final_states={"q0"}))

    # ------------------------------------------------------------------ #
    # Membership and enumeration
    # ------------------------------------------------------------------ #
    @property
    def alphabet(self) -> frozenset:
        """The alphabet Σ."""
        return frozenset(self.dfa.input_symbols)

    def accepts(self, word: str) -> bool:
        """True iff the word belongs to the language."""
        return self.dfa.accepts(word)

    def __contains__(self, word: str) -> bool:
        return self.accepts(word)

    def __iter__(self) -> Iterator[str]:
        """Words in radix order (infinite iterator for an infinite language)."""
        return self.dfa.iter_words()

    def enumerate(self, max_length: int) -> List[str]:
        """Words of length <= ``max_length``, in radix order."""
        return self.dfa.words(max_length)

    def shortest_word(self) -> Optional[str]:
        """Smallest word in radix order (None if the language is empty)."""
        return self.dfa.shortest_word()

    def is_empty(self) -> bool:
        """True iff L = ∅."""
        return self.dfa.is_empty()

    def is_finite(self) -> bool:
        """True iff L is finite."""
        return self.dfa.is_finite()

    def is_universal(self) -> bool:
        """True iff L = Σ*."""
        return self.dfa.is_universal()

    def cardinality(self) -> Optional[int]:
        """Number of words (None if the language is infinite)."""
        if not self.is_finite():
            return None
        return len(self.enumerate(len(self.dfa.states)))

    # ------------------------------------------------------------------ #
    # Conversions
    # ------------------------------------------------------------------ #
    def to_dfa(self) -> ExtendedDFA:
        """The minimal complete DFA (canonical automaton)."""
        return self.dfa

    def to_nfa(self) -> ExtendedNFA:
        """An NFA of the language."""
        return self.dfa.to_nfa()

    def to_regex(self) -> str:
        """A (short) regular expression of the language."""
        return self.dfa.trim().best_regex() if not self.is_empty() else "∅"

    def to_grammar(self) -> Any:
        """A right-linear grammar of the language."""
        return self.dfa.trim().to_grammar()

    def to_cfg(self) -> Any:
        """
        A context-free grammar of the language (a right-linear grammar is
        a particular context-free grammar).
        """
        return self.to_grammar()

    # ------------------------------------------------------------------ #
    # Operations (each returns a new Language)
    # ------------------------------------------------------------------ #
    def _other(self, other: Any) -> "Language":
        if isinstance(other, Language):
            return other
        if isinstance(other, str):
            return Language.from_regex(other, self.alphabet)
        return Language(other)

    def union(self, other: Any) -> "Language":
        """L ∪ M."""
        return Language(self.dfa.product(self._other(other).dfa, "union"))

    def intersection(self, other: Any) -> "Language":
        """L ∩ M."""
        return Language(self.dfa.product(self._other(other).dfa, "intersection"))

    def difference(self, other: Any) -> "Language":
        """L \\ M."""
        return Language(self.dfa.product(self._other(other).dfa, "difference"))

    def symmetric_difference(self, other: Any) -> "Language":
        """L Δ M."""
        return Language(self.dfa.product(self._other(other).dfa, "symmetric_difference"))

    def complement(self) -> "Language":
        """Σ* \\ L."""
        return Language(self.dfa.complement())

    def concatenate(self, other: Any) -> "Language":
        """L·M."""
        return Language(self.dfa.concatenation(self._other(other).dfa))

    def star(self) -> "Language":
        """L* (Kleene star)."""
        return Language(self.dfa.star())

    def plus(self) -> "Language":
        """L⁺ = L·L*."""
        return self.concatenate(self.star())

    def power(self, n: int) -> "Language":
        """Lⁿ (L⁰ = {ε})."""
        result = Language.from_words([""], self.alphabet)
        for _ in range(n):
            result = result.concatenate(self)
        return result

    def reverse(self) -> "Language":
        """Mirror language {w̃ | w ∈ L}."""
        return Language(self.dfa.reverse())

    def shuffle(self, other: Any) -> "Language":
        """
        Shuffle product: every interleaving of a word of L and a word of M
        (automata-lib's ``NFA.shuffle_product``).

        Examples
        --------
        >>> sorted(Language.from_words(['ab']).shuffle(Language.from_words(['c'])).enumerate(3))
        ['abc', 'acb', 'cab']
        """
        o = self._other(other)
        symbols = self.alphabet | o.alphabet
        left = self.dfa.to_nfa()
        right = o.dfa.to_nfa()
        left = ExtendedNFA(states=left.states, input_symbols=symbols,
                           transitions=left.transitions, initial_state=left.initial_state,
                           final_states=left.final_states)
        right = ExtendedNFA(states=right.states, input_symbols=symbols,
                            transitions=right.transitions, initial_state=right.initial_state,
                            final_states=right.final_states)
        return Language(left.shuffle_product(right))

    def left_quotient(self, word: str) -> "Language":
        """u⁻¹L = {w | uw ∈ L} (residual)."""
        return Language(self.dfa.left_quotient_word(word))

    def right_quotient(self, word: str) -> "Language":
        """L·u⁻¹ = {w | wu ∈ L}."""
        return Language(self.dfa.right_quotient_word(word))

    def prefixes(self) -> "Language":
        """Pref(L): every prefix of a word of L."""
        trimmed = self.dfa.trim()
        return Language(trimmed._new_dfa(trimmed.states, trimmed.input_symbols,
                                         trimmed.transitions, trimmed.initial_state,
                                         trimmed.states if not trimmed.is_empty() else ()))

    # ------------------------------------------------------------------ #
    # Comparisons and operators
    # ------------------------------------------------------------------ #
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Language):
            return NotImplemented
        return self.dfa.language_equals(other.dfa)

    def __hash__(self) -> int:
        return hash((len(self.dfa.states), self.alphabet))

    def __le__(self, other: "Language") -> bool:
        return self.dfa.language_subset(other.dfa)

    def __lt__(self, other: "Language") -> bool:
        return self <= other and not self == other

    def __ge__(self, other: "Language") -> bool:
        return other <= self

    def __gt__(self, other: "Language") -> bool:
        return other < self

    def isdisjoint(self, other: "Language") -> bool:
        """True iff L ∩ M = ∅."""
        return self.dfa.language_disjoint(other.dfa)

    def distinguishing_word(self, other: "Language") -> Optional[str]:
        """A shortest word in exactly one of the two languages (or None)."""
        return self.dfa.distinguishing_word(other.dfa)

    __or__ = union
    __and__ = intersection
    __sub__ = difference
    __xor__ = symmetric_difference
    __invert__ = complement
    __add__ = concatenate
    __matmul__ = concatenate

    def __repr__(self) -> str:
        return f"Language({self.to_regex()!r})"

    def __str__(self) -> str:
        return self.to_regex()
