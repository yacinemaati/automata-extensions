"""
Parser: text → regular expression AST (recursive descent).

Accepted syntax (compatible with automata-lib for the regular operators)::

    union          r|s
    concatenation  rs
    star           r*
    plus           r+      (= r r*)
    option         r?      (= ε|r)
    grouping       (r)
    empty word     ()  or  ε
    empty set      ∅

Grammar used by the parser (one function per non-terminal)::

    regex  := term ('|' term)*
    term   := factor+            (an empty term is ε, e.g. 'a|')
    factor := atom ('*' | '+' | '?')*
    atom   := letter | 'ε' | '∅' | '(' regex ')' | '(' ')'

Spaces are ignored. Any other character is a letter.
"""

from __future__ import annotations

from typing import List

from .ast import EMPTY, EPS, Concat, Regex, Star, Symbol, Union

RESERVED = set("()|*+?")


class RegexSyntaxError(ValueError):
    """Raised when a regular expression is syntactically invalid."""


class _Parser:
    def __init__(self, text: str) -> None:
        self.chars: List[str] = [c for c in text if not c.isspace()]
        self.pos = 0

    def peek(self) -> str:
        return self.chars[self.pos] if self.pos < len(self.chars) else ""

    def take(self) -> str:
        char = self.peek()
        self.pos += 1
        return char

    def error(self, message: str) -> RegexSyntaxError:
        return RegexSyntaxError(f"{message} (position {self.pos})")

    def parse(self) -> Regex:
        if not self.chars:
            return EPS
        tree = self.regex()
        if self.pos != len(self.chars):
            raise self.error(f"unexpected character {self.peek()!r}")
        return tree

    def regex(self) -> Regex:
        alternatives = [self.term()]
        while self.peek() == "|":
            self.take()
            alternatives.append(self.term())
        return alternatives[0] if len(alternatives) == 1 else Union(tuple(alternatives))

    def term(self) -> Regex:
        factors = []
        while self.peek() and self.peek() not in "|)":
            factors.append(self.factor())
        if not factors:
            return EPS
        return factors[0] if len(factors) == 1 else Concat(tuple(factors))

    def factor(self) -> Regex:
        node = self.atom()
        while self.peek() in ("*", "+", "?") and self.peek():
            operator = self.take()
            if operator == "*":
                node = Star(node)
            elif operator == "+":
                node = Concat((node, Star(node)))
            else:
                node = Union((EPS, node))
        return node

    def atom(self) -> Regex:
        char = self.take()
        if char == "(":
            if self.peek() == ")":
                self.take()
                return EPS
            inner = self.regex()
            if self.take() != ")":
                raise self.error("missing ')'")
            return inner
        if char == "ε":
            return EPS
        if char == "∅":
            return EMPTY
        if char == "" or char in RESERVED:
            raise self.error(f"unexpected {char!r}" if char else "unexpected end")
        return Symbol(char)


def parse_regex(text: str) -> Regex:
    """
    Parse a regular expression written as a string.

    The tree is built *as written* (no simplification): use
    ``.simplify()`` to normalise it.

    Parameters
    ----------
    text : str
        The expression, e.g. ``'(a|b)*abb'``.

    Returns
    -------
    Regex
        The abstract syntax tree.

    Raises
    ------
    RegexSyntaxError
        If the expression is not well formed.

    Complexity
    ----------
    O(|text|).

    Examples
    --------
    >>> parse_regex('a(b|c)*')
    ... # doctest: +NORMALIZE_WHITESPACE
    Concat(items=(Symbol(symbol='a'),
                  Star(inner=Union(items=(Symbol(symbol='b'), Symbol(symbol='c'))))))
    >>> str(parse_regex('a+'))
    'aa*'
    """
    if isinstance(text, Regex):
        return text
    return _Parser(text).parse()
