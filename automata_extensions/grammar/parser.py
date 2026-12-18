"""
Text notation of grammars.

One rule per line, alternatives separated by ``|``, arrow ``->`` or ``→``::

    S -> aSb | ε
    A -> a A | B c
    B -> b | eps

Rules for reading a right-hand side:

* ``ε``, ``eps`` or an empty alternative is the empty word;
* the left-hand side of the first rule is the axiom (start symbol);
* tokens separated by spaces are read separately. A token equal to the
  name of a left-hand side (e.g. ``q0``, ``Expr``) is a non-terminal (a
  left-hand side is one name if it is a capitalised word such as ``Expr``
  or contains no capital letter such as ``q0``; ``CB`` or ``aB`` are
  sequences of symbols);
  otherwise the token is read character by character: an upper-case letter
  (possibly followed by digits or apostrophes: ``A``, ``B1``, ``S'``) is a
  non-terminal, any other character is a terminal;
* an optional first line ``N: S A B`` declares the non-terminals
  explicitly; the longest declared name wins (``AB`` is one symbol if
  declared, ``A B`` with a space are two symbols).

The left-hand side may be a sequence of symbols (``aSb -> ab``) for
context-sensitive or unrestricted grammars.
"""

from __future__ import annotations

import re
from typing import List, Optional, Set, Tuple

EPSILON_WORDS = {"ε", "eps", "epsilon", "λ"}
_NAME = re.compile(r"^[A-Z][a-z0-9_']*$")
_ARROW = re.compile(r"\s*(?:->|→|::=)\s*")


class GrammarSyntaxError(ValueError):
    """Raised when the text of a grammar cannot be read."""


def _tokenize(text: str, known: Set[str], declared: Optional[Set[str]]) -> List[Tuple[str, bool]]:
    """
    Split one alternative into symbols. Returns ``(symbol, is_nonterminal)``.
    """
    symbols: List[Tuple[str, bool]] = []
    for token in text.split():
        if token in EPSILON_WORDS:
            continue
        if declared is not None:
            i = 0
            while i < len(token):
                match = max((n for n in declared if token.startswith(n, i)),
                            key=len, default=None)
                if match:
                    symbols.append((match, True))
                    i += len(match)
                else:
                    symbols.append((token[i], False))
                    i += 1
            continue
        if token in known:
            symbols.append((token, True))
            continue
        i = 0
        while i < len(token):
            char = token[i]
            name = max((n for n in known if token.startswith(n, i)), key=len, default=None)
            if name is not None:  # a left-hand side name glued to terminals (a1, bQ2)
                symbols.append((name, True))
                i += len(name)
            elif char.isupper():
                j = i + 1
                while j < len(token) and (token[j].isdigit() or token[j] == "'"):
                    j += 1
                symbols.append((token[i:j], True))
                i = j
            else:
                symbols.append((char, False))
                i += 1
    return symbols


def parse_grammar_text(text: str):  # noqa: ANN201
    """
    Read the text of a grammar.

    Returns
    -------
    tuple
        ``(nonterminals, terminals, productions, start)`` where productions
        are pairs ``(lhs_tuple, rhs_tuple)``.

    Raises
    ------
    GrammarSyntaxError

    Complexity
    ----------
    O(|text| · d) where d is the number of declared non-terminals.

    Examples
    --------
    >>> n, t, p, s = parse_grammar_text("S -> aSb | ε")
    >>> sorted(n), sorted(t), s
    (['S'], ['a', 'b'], 'S')
    >>> p
    [(('S',), ('a', 'S', 'b')), (('S',), ())]
    """
    lines = [line.strip() for line in text.strip().splitlines()]
    lines = [line for line in lines if line and not line.startswith("#")]
    declared: Optional[Set[str]] = None
    if lines and re.match(r"^N\s*:", lines[0]):
        declared = set(lines[0].split(":", 1)[1].split())
        lines = lines[1:]
    if not lines:
        raise GrammarSyntaxError("the grammar has no rule")

    raw_rules = []
    for number, line in enumerate(lines, start=1):
        parts = _ARROW.split(line, maxsplit=1)
        if len(parts) != 2:
            raise GrammarSyntaxError(f"line {number}: missing arrow '->' in {line!r}")
        lhs_text, rhs_text = parts
        if _ARROW.search(rhs_text):
            raise GrammarSyntaxError(f"line {number}: several rules on one line; "
                                     "write one rule per line")
        raw_rules.append((number, lhs_text.strip(), rhs_text))

    # A left-hand side is one multi-character name (Expr, S1, q0, 0) when it
    # is a capitalised word or has no capital letter; otherwise (CB, aB,
    # aSb) it is a sequence of symbols, as in a context-sensitive rule.
    known = {lhs for _, lhs, _ in raw_rules
             if " " not in lhs and (_NAME.match(lhs) or not any(c.isupper() for c in lhs))}
    nonterminals: Set[str] = set()
    terminals: Set[str] = set()
    productions = []
    start = None
    for number, lhs_text, rhs_text in raw_rules:
        lhs = _tokenize(lhs_text, known, declared)
        if not lhs or not any(is_nt for _, is_nt in lhs):
            raise GrammarSyntaxError(f"line {number}: the left-hand side must contain "
                                     "a non-terminal")
        if start is None:
            if len(lhs) != 1:
                raise GrammarSyntaxError("the first rule must have a single non-terminal "
                                         "on its left-hand side (the axiom)")
            start = lhs[0][0]
        for alternative in rhs_text.split("|"):
            rhs = _tokenize(alternative, known, declared)
            for symbol, is_nt in lhs + rhs:
                (nonterminals if is_nt else terminals).add(symbol)
            productions.append((tuple(s for s, _ in lhs), tuple(s for s, _ in rhs)))
    clash = nonterminals & terminals
    if clash:
        raise GrammarSyntaxError(f"symbols used both as terminal and non-terminal: {sorted(clash)}")
    return nonterminals, terminals, productions, start
