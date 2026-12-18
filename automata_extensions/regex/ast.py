"""
Abstract syntax tree (AST) of regular expressions.

automata-lib represents a regular expression as a plain string. To implement
symbolic algorithms (simplification, Brzozowski derivatives, positions,
Arden's lemma, state elimination), we need a *tree*:

    EmptySet      ∅            (no word)
    Epsilon       ε            (the empty word), written ``()`` by automata-lib
    Symbol('a')   a
    Union(r, s, ...)   r|s|...
    Concat(r, s, ...)  rs...
    Star(r)       r*

Nodes are immutable (frozen dataclasses), hashable and comparable, so they
can be used as automaton states (Brzozowski construction) or dictionary keys.

Two families of constructors exist:

* the classes themselves (``Union((a, b))``) build the tree *as written*;
* the *smart constructors* :func:`union`, :func:`concat`, :func:`star`
  simplify on the fly (∅ is absorbing for concatenation, neutral for union,
  ε is neutral for concatenation, union is associative, commutative and
  idempotent, ...). They guarantee that the Brzozowski construction
  terminates (Brzozowski, 1964: finitely many *dissimilar* derivatives).

``str(r)`` gives the syntax of automata-lib (so the result can be passed to
``NFA.from_regex``); :meth:`Regex.pretty` gives the textbook notation with
``ε`` and ``∅``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Iterable, Tuple

# precedence levels used when printing
_UNION, _CONCAT, _STAR, _ATOM = 0, 1, 2, 3


class Regex:
    """
    Base class of every node. All the algorithms are methods of this class.

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> r = parse_regex('(a|b)*abb')
    >>> r.nullable(), str(r.derivative('a'))
    (False, '(a|b)*abb|bb')
    """

    __slots__ = ()

    # ------------------------------------------------------------------ #
    # Basic properties
    # ------------------------------------------------------------------ #
    def nullable(self) -> bool:
        """
        True iff the empty word belongs to the language (``ν(r)``).

        Complexity
        ----------
        O(|r|).
        """
        raise NotImplementedError

    def symbols(self) -> FrozenSet[str]:
        """
        Set of the letters occurring in the expression.

        Complexity
        ----------
        O(|r|).
        """
        raise NotImplementedError

    def size(self) -> int:
        """Number of nodes of the tree (a measure of the expression size)."""
        raise NotImplementedError

    def is_empty_language(self) -> bool:
        """
        True iff the expression denotes ∅ (structural test on the
        simplified expression, exact thanks to the smart constructors).
        """
        return isinstance(self.simplify(), EmptySet)

    # ------------------------------------------------------------------ #
    # Printing
    # ------------------------------------------------------------------ #
    def _prec(self, pretty: bool = False) -> int:
        raise NotImplementedError

    def _render(self, pretty: bool) -> str:
        raise NotImplementedError

    def _wrap(self, child: "Regex", level: int, pretty: bool) -> str:
        text = child._render(pretty)
        return f"({text})" if child._prec(pretty) < level else text

    def __str__(self) -> str:
        return self._render(pretty=False)

    def pretty(self) -> str:
        """
        Textbook notation: ``ε`` for the empty word, ``∅`` for the empty
        language (``str()`` uses the automata-lib syntax instead).

        Examples
        --------
        >>> from automata_extensions.regex import parse_regex
        >>> parse_regex('a|()').pretty()
        'a|ε'
        """
        return self._render(pretty=True)

    def tree(self) -> str:
        """
        ASCII drawing of the abstract syntax tree.

        Examples
        --------
        >>> from automata_extensions.regex import parse_regex
        >>> print(parse_regex('a(b|c)*').tree())
        Concat
        ├── Symbol a
        └── Star
            └── Union
                ├── Symbol b
                └── Symbol c
        """
        lines = [self._node_label()]
        children = self._children()
        for i, child in enumerate(children):
            last = i == len(children) - 1
            sub = child.tree().split("\n")
            lines.append(("└── " if last else "├── ") + sub[0])
            lines.extend(("    " if last else "│   ") + s for s in sub[1:])
        return "\n".join(lines)

    def _node_label(self) -> str:
        return type(self).__name__

    def _children(self) -> Tuple["Regex", ...]:
        return ()

    # ------------------------------------------------------------------ #
    # Algorithms (implemented in other modules, exposed here as methods)
    # ------------------------------------------------------------------ #
    def simplify(self) -> "Regex":
        """
        Equivalent, simpler expression (rebuilt with the smart
        constructors, plus a few classical rewriting rules such as
        ``r*r* → r*``, ``(r*)* → r*``, ``ε|rr* → r*``, ``r|r* → r*``).

        The result denotes the same language; it is not guaranteed to be
        the *shortest* equivalent expression (that problem is
        PSPACE-hard).

        Complexity
        ----------
        O(|r|²) in the worst case (sorting / deduplication of unions).

        Examples
        --------
        >>> from automata_extensions.regex import parse_regex
        >>> str(parse_regex('(a*)*|()|a').simplify())
        'a*'
        """
        from .simplify import simplify

        return simplify(self)

    def derivative(self, symbol: str) -> "Regex":
        """
        Brzozowski derivative ``a⁻¹r`` = expression of
        ``{w : aw ∈ L(r)}`` (item 49).

        Rules: ``a⁻¹∅ = a⁻¹ε = ∅``; ``a⁻¹a = ε``; ``a⁻¹b = ∅``;
        ``a⁻¹(r|s) = a⁻¹r | a⁻¹s``;
        ``a⁻¹(rs) = (a⁻¹r)s | ν(r)·a⁻¹s``; ``a⁻¹(r*) = (a⁻¹r) r*``.

        Complexity
        ----------
        O(|r|) nodes created (before simplification).
        """
        from .derivatives import derivative

        return derivative(self, symbol)

    def derivative_word(self, word: str) -> "Regex":
        """
        Derivative by a word: ``(aw)⁻¹r = w⁻¹(a⁻¹r)``.

        Complexity
        ----------
        O(|w| · |r|) (sizes stay bounded thanks to simplification).
        """
        result: Regex = self
        for symbol in word:
            result = result.derivative(symbol)
        return result

    def accepts(self, word: str) -> bool:
        """
        Membership test with derivatives: ``w ∈ L(r) ⟺ ν(w⁻¹r)``.
        No automaton is built.

        Examples
        --------
        >>> from automata_extensions.regex import parse_regex
        >>> r = parse_regex('(ab)*')
        >>> r.accepts('abab'), r.accepts('aba')
        (True, False)
        """
        return self.derivative_word(word).nullable()

    def positions(self) -> "PositionAnalysis":  # noqa: F821
        """
        Glushkov / Aho-Sethi-Ullman position analysis: ``nullable``,
        ``firstpos``, ``lastpos`` and ``followpos`` (see
        :class:`~automata_extensions.regex.positions.PositionAnalysis`).
        """
        from .positions import PositionAnalysis

        return PositionAnalysis(self)

    def firstpos(self) -> FrozenSet[int]:
        """Positions that can start a word (letters numbered from 1)."""
        return self.positions().firstpos

    def lastpos(self) -> FrozenSet[int]:
        """Positions that can end a word."""
        return self.positions().lastpos

    def followpos(self) -> dict:
        """``followpos[i]`` = positions that can follow position ``i``."""
        return self.positions().followpos

    def to_nfa(self, input_symbols: Iterable[str] = ()):  # noqa: ANN201
        """
        Thompson construction (item 51): NFA with epsilon transitions,
        built by induction on the tree. See
        :func:`automata_extensions.regex.thompson.thompson`.
        """
        from .thompson import thompson

        return thompson(self, input_symbols)

    def to_glushkov_nfa(self, input_symbols: Iterable[str] = ()):  # noqa: ANN201
        """
        Glushkov (position) automaton: NFA without epsilon transitions,
        with ``1 + number of letters`` states.
        """
        return self.positions().to_glushkov_nfa(input_symbols)

    def to_dfa(self, input_symbols: Iterable[str] = (), method: str = "derivatives"):  # noqa: ANN201,E501
        """
        Direct conversion of the expression into a DFA (no NFA in between).

        Parameters
        ----------
        input_symbols : iterable of str, optional
            Alphabet (default: letters of the expression).
        method : {'derivatives', 'positions'}
            * ``'derivatives'``: Brzozowski automaton, states = derivatives;
            * ``'positions'``: Aho-Sethi-Ullman construction with
              ``followpos`` (states = sets of positions).
        """
        if method == "derivatives":
            from .derivatives import brzozowski_dfa

            return brzozowski_dfa(self, input_symbols)
        if method == "positions":
            return self.positions().to_dfa(input_symbols)
        raise ValueError("method must be 'derivatives' or 'positions'")

    # ------------------------------------------------------------------ #
    # Operators: r | s, r + s (concatenation), r.star()
    # ------------------------------------------------------------------ #
    def __or__(self, other: "Regex") -> "Regex":
        return union(self, other)

    def __add__(self, other: "Regex") -> "Regex":
        return concat(self, other)

    def star(self) -> "Regex":
        """Kleene star (simplifying)."""
        return star(self)


@dataclass(frozen=True)
class EmptySet(Regex):
    """The empty language ∅."""

    __slots__ = ()

    def nullable(self) -> bool:
        return False

    def symbols(self) -> FrozenSet[str]:
        return frozenset()

    def size(self) -> int:
        return 1

    def _prec(self, pretty: bool = False) -> int:
        return _ATOM

    def _render(self, pretty: bool) -> str:
        return "∅"

    def __repr__(self) -> str:
        return "EmptySet()"


@dataclass(frozen=True)
class Epsilon(Regex):
    """The language {ε} containing only the empty word."""

    __slots__ = ()

    def nullable(self) -> bool:
        return True

    def symbols(self) -> FrozenSet[str]:
        return frozenset()

    def size(self) -> int:
        return 1

    def _prec(self, pretty: bool = False) -> int:
        return _ATOM

    def _render(self, pretty: bool) -> str:
        return "ε" if pretty else "()"

    def __repr__(self) -> str:
        return "Epsilon()"


@dataclass(frozen=True)
class Symbol(Regex):
    """A single letter."""

    __slots__ = ("symbol",)
    symbol: str

    def nullable(self) -> bool:
        return False

    def symbols(self) -> FrozenSet[str]:
        return frozenset({self.symbol})

    def size(self) -> int:
        return 1

    def _prec(self, pretty: bool = False) -> int:
        return _ATOM

    def _render(self, pretty: bool) -> str:
        return self.symbol

    def _node_label(self) -> str:
        return f"Symbol {self.symbol}"


@dataclass(frozen=True)
class Union(Regex):
    """Union (alternation) of two or more expressions: ``r|s|...``."""

    __slots__ = ("items",)
    items: Tuple[Regex, ...]

    def nullable(self) -> bool:
        return any(r.nullable() for r in self.items)

    def symbols(self) -> FrozenSet[str]:
        return frozenset().union(*(r.symbols() for r in self.items))

    def size(self) -> int:
        return 1 + sum(r.size() for r in self.items)

    def _prec(self, pretty: bool = False) -> int:
        if not pretty and any(isinstance(r, Epsilon) for r in self.items):
            return _STAR  # rendered as r? or (r|s)?
        return _UNION

    def _render(self, pretty: bool) -> str:
        others = [r for r in self.items if not isinstance(r, Epsilon)]
        has_epsilon = len(others) < len(self.items)
        if has_epsilon and len(others) == 1 and len(self.items) == 2 and not pretty:
            return self._wrap(others[0], _ATOM, pretty) + "?"
        if has_epsilon and not pretty:
            # automata-lib: (r|s)? is clearer than r|s|()
            inner = "|".join(self._wrap(r, _UNION, pretty) for r in others)
            return f"({inner})?"
        return "|".join(self._wrap(r, _UNION + 1, pretty) for r in self.items)

    def _children(self) -> Tuple[Regex, ...]:
        return self.items


@dataclass(frozen=True)
class Concat(Regex):
    """Concatenation of two or more expressions: ``rs...``."""

    __slots__ = ("items",)
    items: Tuple[Regex, ...]

    def nullable(self) -> bool:
        return all(r.nullable() for r in self.items)

    def symbols(self) -> FrozenSet[str]:
        return frozenset().union(*(r.symbols() for r in self.items))

    def size(self) -> int:
        return 1 + sum(r.size() for r in self.items)

    def _prec(self, pretty: bool = False) -> int:
        return _CONCAT

    def _render(self, pretty: bool) -> str:
        return "".join(self._wrap(r, _CONCAT + 1, pretty) for r in self.items)

    def _children(self) -> Tuple[Regex, ...]:
        return self.items


@dataclass(frozen=True)
class Star(Regex):
    """Kleene star ``r*``."""

    __slots__ = ("inner",)
    inner: Regex

    def nullable(self) -> bool:
        return True

    def symbols(self) -> FrozenSet[str]:
        return self.inner.symbols()

    def size(self) -> int:
        return 1 + self.inner.size()

    def _prec(self, pretty: bool = False) -> int:
        return _STAR

    def _render(self, pretty: bool) -> str:
        return self._wrap(self.inner, _ATOM, pretty) + "*"

    def _children(self) -> Tuple[Regex, ...]:
        return (self.inner,)


# ---------------------------------------------------------------------- #
# Smart constructors
# ---------------------------------------------------------------------- #
EMPTY = EmptySet()
EPS = Epsilon()


def _sort_key(r: Regex) -> Tuple[int, str]:
    """Canonical order of union members (Epsilon first, then by text)."""
    return (0 if isinstance(r, Epsilon) else 1, str(r))


def union(*items: Regex) -> Regex:
    """
    Simplifying union: flattens nested unions, removes ∅ and duplicates,
    sorts the members (associativity, commutativity, idempotence), and
    drops ε when another member is already nullable.

    Complexity
    ----------
    O(k log k) for k members.

    Examples
    --------
    >>> str(union(Symbol('b'), EMPTY, Symbol('a'), Symbol('b')))
    'a|b'
    """
    flat = []
    for r in items:
        flat.extend(r.items if isinstance(r, Union) else [r])
    members = {r for r in flat if not isinstance(r, EmptySet)}
    if EPS in members and any(r.nullable() for r in members if r != EPS):
        members.discard(EPS)
    if not members:
        return EMPTY
    if len(members) == 1:
        return next(iter(members))
    return Union(tuple(sorted(members, key=_sort_key)))


def concat(*items: Regex) -> Regex:
    """
    Simplifying concatenation: flattens, ∅ is absorbing, ε is neutral.

    Complexity
    ----------
    O(k) for k factors.

    Examples
    --------
    >>> str(concat(Symbol('a'), EPS, Symbol('b')))
    'ab'
    """
    flat = []
    for r in items:
        if isinstance(r, EmptySet):
            return EMPTY
        if isinstance(r, Epsilon):
            continue
        flat.extend(r.items if isinstance(r, Concat) else [r])
    if not flat:
        return EPS
    if len(flat) == 1:
        return flat[0]
    return Concat(tuple(flat))


def star(r: Regex) -> Regex:
    """
    Simplifying star: ``∅* = ε* = ε``, ``(r*)* = r*``, ``(ε|r)* = r*``.

    Complexity
    ----------
    O(1) (plus O(k) to remove ε from a union of k members).

    Examples
    --------
    >>> str(star(star(Symbol('a'))))
    'a*'
    """
    if isinstance(r, (EmptySet, Epsilon)):
        return EPS
    if isinstance(r, Star):
        return r
    if isinstance(r, Union) and EPS in r.items:
        return star(union(*(x for x in r.items if x != EPS)))
    return Star(r)


def symbol(a: str) -> Regex:
    """Smart constructor of a one-letter expression."""
    return Symbol(a)


def reverse(r: Regex) -> Regex:
    """
    Mirror expression: ``L(reverse(r)) = {w̃ | w ∈ L(r)}``.

    Complexity
    ----------
    O(|r|).

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> str(reverse(parse_regex('ab(c|de)*')))
    '(c|ed)*ba'
    """
    if isinstance(r, Concat):
        return concat(*(reverse(x) for x in reversed(r.items)))
    if isinstance(r, Union):
        return union(*(reverse(x) for x in r.items))
    if isinstance(r, Star):
        return star(reverse(r.inner))
    return r


Regex.reverse = reverse  # type: ignore[attr-defined]
