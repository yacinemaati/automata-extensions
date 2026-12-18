"""
Grammars of the Chomsky hierarchy (items 55 and 56, §2.3 « volet grammaires »).

Class hierarchy (each class adds the algorithms that are decidable or
meaningful at its level)::

    Grammar                       type 0 (unrestricted): derivation steps,
      │                           bounded search of a derivation
      ├── ContextSensitiveGrammar type 1: membership is decidable
      └── ContextFreeGrammar      type 2: Earley parser, parse trees,
            │                     leftmost/rightmost derivations, cleaning,
            │                     normal forms, CYK, push-down automaton
            └── RegularGrammar    type 3: conversion to an NFA

``Grammar.from_string(text)`` reads a grammar and returns an instance of
the **most specific** class. Grammars are immutable: every transformation
returns a new grammar.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from itertools import product as cartesian
from typing import (
    Any,
    Dict,
    FrozenSet,
    Iterable,
    List,
    Optional,
    Set,
    Tuple,
)

from .earley import EarleyParser
from .parse_tree import ParseTree, _render_form
from .parser import parse_grammar_text

Form = Tuple[str, ...]


class NotStronglyRegularError(ValueError):
    """The grammar cannot be turned into a regular expression by Arden."""

    def _render_traceback_(self) -> List[str]:  # IPython: message only
        return [f"NotStronglyRegularError: {self}"]


@dataclass(frozen=True)
class Production:
    """
    A production ``lhs → rhs`` (sequences of symbols; ``rhs = ()`` is ε).
    """

    lhs: Form
    rhs: Form

    def __str__(self) -> str:
        return f"{_render_form(self.lhs)} → {_render_form(self.rhs)}"


class Grammar:
    """
    Unrestricted grammar (type 0) ``G = (N, T, P, S)``.

    Parameters
    ----------
    nonterminals, terminals : iterable of str
        Disjoint sets of symbols (a symbol may have several characters).
    productions : iterable of Production or (lhs, rhs) pairs
        ``lhs`` and ``rhs`` are sequences of symbols; a string is read as
        a sequence of one-character symbols.
    start : str
        The axiom.

    Examples
    --------
    >>> g = Grammar.from_string("S -> aSb | ε")
    >>> type(g).__name__, g.chomsky_type()
    ('ContextFreeGrammar', 2)
    >>> print(g)
    S → aSb | ε
    """

    def __init__(self, nonterminals: Iterable[str], terminals: Iterable[str],
                 productions: Iterable[Any], start: str) -> None:
        self.nonterminals: FrozenSet[str] = frozenset(nonterminals)
        self.terminals: FrozenSet[str] = frozenset(terminals)
        prods = []
        for p in productions:
            if not isinstance(p, Production):
                lhs, rhs = p
                p = Production(tuple(lhs), tuple(rhs))
            if p not in prods:
                prods.append(p)
        self.productions: Tuple[Production, ...] = tuple(prods)
        self.start = start
        self._validate()

    # ------------------------------------------------------------------ #
    # Construction / display
    # ------------------------------------------------------------------ #
    def _validate(self) -> None:
        if self.nonterminals & self.terminals:
            raise ValueError("terminals and non-terminals must be disjoint")
        if self.start not in self.nonterminals:
            raise ValueError(f"the axiom {self.start!r} is not a non-terminal")
        symbols = self.nonterminals | self.terminals
        for p in self.productions:
            if not p.lhs or not any(s in self.nonterminals for s in p.lhs):
                raise ValueError(f"{p}: the left-hand side needs a non-terminal")
            unknown = set(p.lhs + p.rhs) - symbols
            if unknown:
                raise ValueError(f"{p}: unknown symbols {sorted(unknown)}")

    @staticmethod
    def from_string(text: str) -> "Grammar":
        """
        Read a grammar (notation of :mod:`automata_extensions.grammar.parser`)
        and return an instance of the most specific class.

        Complexity
        ----------
        O(|text|).
        """
        nonterminals, terminals, productions, start = parse_grammar_text(text)
        return Grammar(nonterminals, terminals, productions, start).specialize()

    def specialize(self) -> "Grammar":
        """Same grammar as an instance of the most specific class."""
        kind = self.chomsky_type()
        cls = {0: UnrestrictedGrammar, 1: ContextSensitiveGrammar,
               2: ContextFreeGrammar, 3: RegularGrammar}[kind]
        return cls(self.nonterminals, self.terminals, self.productions, self.start)

    def _with(self, productions: Iterable[Any], start: Optional[str] = None,
              extra_nonterminals: Iterable[str] = ()) -> "Grammar":
        """New grammar of the same class with other productions."""
        prods = [p if isinstance(p, Production) else Production(*p) for p in productions]
        start = start or self.start
        used = {s for p in prods for s in p.lhs + p.rhs}
        nts = {s for s in used if s in self.nonterminals} | set(extra_nonterminals) | {start}
        return type(self)(nts, self.terminals, prods, start)

    def rules(self, lhs: Any) -> List[Form]:
        """Right-hand sides of the productions whose left-hand side is ``lhs``."""
        key = (lhs,) if isinstance(lhs, str) else tuple(lhs)
        return [p.rhs for p in self.productions if p.lhs == key]

    def __str__(self) -> str:
        order: List[Form] = []
        for p in self.productions:
            if p.lhs not in order:
                order.append(p.lhs)
        start = (self.start,)
        if start in order:
            order.remove(start)
            order.insert(0, start)
        lines = []
        for lhs in order:
            alternatives = [_render_form(p.rhs) for p in self.productions if p.lhs == lhs]
            lines.append(f"{_render_form(lhs)} → " + " | ".join(alternatives))
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self)!r})"

    def __eq__(self, other: Any) -> bool:
        return (isinstance(other, Grammar) and self.start == other.start
                and set(self.productions) == set(other.productions))

    def __hash__(self) -> int:
        return hash((self.start, frozenset(self.productions)))

    # ------------------------------------------------------------------ #
    # Chomsky hierarchy
    # ------------------------------------------------------------------ #
    def is_context_sensitive(self) -> bool:
        """
        Type 1 (non-contracting): ``|lhs| <= |rhs|`` for every production,
        except ``S → ε`` if S never appears on a right-hand side.
        """
        start_on_right = any(self.start in p.rhs for p in self.productions)
        for p in self.productions:
            if not p.rhs and p.lhs == (self.start,) and not start_on_right:
                continue
            if len(p.lhs) > len(p.rhs):
                return False
        return True

    def is_context_free(self) -> bool:
        """Type 2: every left-hand side is a single non-terminal."""
        return all(len(p.lhs) == 1 and p.lhs[0] in self.nonterminals
                   for p in self.productions)

    def is_right_linear(self) -> bool:
        """Context-free, and every rhs is ``w`` or ``wB`` (w terminal word)."""
        return self.is_context_free() and all(
            all(s in self.terminals for s in p.rhs[:-1]) for p in self.productions)

    def is_left_linear(self) -> bool:
        """Context-free, and every rhs is ``w`` or ``Bw`` (w terminal word)."""
        return self.is_context_free() and all(
            all(s in self.terminals for s in p.rhs[1:]) for p in self.productions)

    def is_regular(self) -> bool:
        """Type 3: right-linear or left-linear."""
        return self.is_right_linear() or self.is_left_linear()

    def chomsky_type(self) -> int:
        """
        Type of the grammar in the Chomsky hierarchy (3 = regular,
        2 = context-free, 1 = context-sensitive, 0 = unrestricted).

        Examples
        --------
        >>> Grammar.from_string("S -> aS | b").chomsky_type()
        3
        >>> csg = "S -> aSBC | aBC\\nCB -> BC\\naB -> ab\\nbB -> bb\\nbC -> bc\\ncC -> cc"
        >>> Grammar.from_string(csg).chomsky_type()
        1
        """
        if self.is_regular():
            return 3
        if self.is_context_free():
            return 2
        if self.is_context_sensitive():
            return 1
        return 0

    # ------------------------------------------------------------------ #
    # Derivations (all types)
    # ------------------------------------------------------------------ #
    def derive(self, form: Any, production: Any, position: Optional[int] = None) -> Form:
        """
        Apply one production to a sentential form (one derivation step).

        Parameters
        ----------
        form : str or tuple of symbols
            The sentential form (a string is split into characters).
        production : Production or (lhs, rhs)
        position : int, optional
            Index where the left-hand side is replaced; by default its
            leftmost occurrence.

        Returns
        -------
        tuple of symbols

        Complexity
        ----------
        O(|form|).

        Examples
        --------
        >>> g = Grammar.from_string("S -> aSb | ε")
        >>> g.derive("S", ("S", "aSb"))
        ('a', 'S', 'b')
        """
        form = tuple(form)
        if not isinstance(production, Production):
            production = Production(tuple(production[0]), tuple(production[1]))
        if production not in self.productions:
            raise ValueError(f"{production} is not a production of the grammar")
        lhs, k = production.lhs, len(production.lhs)
        positions = [i for i in range(len(form) - k + 1) if form[i:i + k] == lhs]
        if not positions:
            raise ValueError(f"{_render_form(lhs)} does not occur in {_render_form(form)}")
        if position is None:
            position = positions[0]
        elif position not in positions:
            raise ValueError(f"{_render_form(lhs)} does not occur at position {position}")
        return form[:position] + production.rhs + form[position + k:]

    def successors(self, form: Any) -> List[Form]:
        """Every sentential form obtained from ``form`` in one step."""
        form = tuple(form)
        result = []
        for p in self.productions:
            k = len(p.lhs)
            for i in range(len(form) - k + 1):
                if form[i:i + k] == p.lhs:
                    new = form[:i] + p.rhs + form[i + k:]
                    if new not in result:
                        result.append(new)
        return result

    def find_derivation(self, word: str, max_length: Optional[int] = None,
                        max_forms: int = 200_000) -> Optional[List[Form]]:
        """
        Search a derivation ``S ⇒* word`` by breadth-first search on the
        sentential forms (shortest derivation first).

        Forms longer than ``max_length`` are discarded. For a
        non-contracting (type 1) grammar, ``max_length = |word|`` is exact,
        so the search is a **decision procedure**. For a type 0 grammar the
        problem is undecidable: the search is bounded (``max_forms``) and
        may miss derivations that need longer intermediate forms.

        Returns
        -------
        list of forms, or None

        Complexity
        ----------
        Exponential in |word| in the worst case.
        """
        target = tuple(word)
        if max_length is None:
            max_length = len(word) if self.is_context_sensitive() else len(word) + 4
        start = (self.start,)
        parent: Dict[Form, Optional[Form]] = {start: None}
        queue = deque([start])
        while queue and len(parent) < max_forms:
            form = queue.popleft()
            if form == target:
                path = []
                while form is not None:
                    path.append(form)
                    form = parent[form]
                return path[::-1]
            for new in self.successors(form):
                if len(new) <= max_length and new not in parent:
                    parent[new] = form
                    queue.append(new)
        return None

    def accepts(self, word: str) -> bool:
        """
        True if ``word`` is generated (bounded search for type 0, see
        :meth:`find_derivation`; exact for types 1, 2 and 3).
        """
        return self.find_derivation(word) is not None

    def derivation_string(self, word: str) -> Optional[str]:
        """A derivation ``S ⇒ ... ⇒ word`` as text, or None."""
        path = self.find_derivation(word)
        return None if path is None else " ⇒ ".join(_render_form(f) for f in path)

    def words(self, max_length: int) -> List[str]:
        """
        Words of the language of length <= ``max_length`` (by increasing
        length, then alphabetical order), by testing every candidate word.

        Complexity
        ----------
        O(|T|^max_length) membership tests.
        """
        alphabet = sorted(t for t in self.terminals if len(t) == 1)
        result = []
        for n in range(max_length + 1):
            for letters in cartesian(alphabet, repeat=n):
                word = "".join(letters)
                if self.accepts(word):
                    result.append(word)
        return result


class UnrestrictedGrammar(Grammar):
    """Type 0 grammar (only bounded search of derivations is possible)."""


class ContextSensitiveGrammar(Grammar):
    """
    Type 1 grammar: membership is decidable (sentential forms never
    shrink, so a derivation of ``w`` only uses forms of length <= |w|).

    Examples
    --------
    >>> g = Grammar.from_string('''S -> aSBC | aBC
    ... CB -> BC
    ... aB -> ab
    ... bB -> bb
    ... bC -> bc
    ... cC -> cc''')
    >>> g.accepts('aabbcc'), g.accepts('aabbc')
    (True, False)
    """


class ContextFreeGrammar(Grammar):
    """
    Context-free grammar (type 2).

    Examples
    --------
    >>> g = ContextFreeGrammar.from_string("E -> E+T | T\\nT -> T*F | F\\nF -> (E) | a")
    >>> g.accepts("a+a*a"), g.accepts("a+*a")
    (True, False)
    >>> print(g.parse("a+a").leftmost_derivation_string())
    E ⇒ E+T ⇒ T+T ⇒ F+T ⇒ a+T ⇒ a+F ⇒ a+a
    """

    @staticmethod
    def from_string(text: str) -> "ContextFreeGrammar":
        """Read a grammar that must be context-free."""
        g = Grammar.from_string(text)
        if not g.is_context_free():
            raise ValueError("this grammar is not context-free")
        if isinstance(g, ContextFreeGrammar):
            return g
        return ContextFreeGrammar(g.nonterminals, g.terminals, g.productions, g.start)

    def _validate(self) -> None:
        super()._validate()
        if not self.is_context_free():
            raise ValueError("a context-free grammar needs a single non-terminal "
                             "on each left-hand side")

    def _cf_rules(self) -> List[Tuple[str, Form]]:
        return [(p.lhs[0], p.rhs) for p in self.productions]

    # ------------------------------------------------------------------ #
    # Analysis of the non-terminals
    # ------------------------------------------------------------------ #
    def nullable_nonterminals(self) -> FrozenSet[str]:
        """
        Non-terminals that derive ε (fixed point).

        Complexity
        ----------
        O(|N| · |P|).
        """
        nullable: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for lhs, rhs in self._cf_rules():
                if lhs not in nullable and all(s in nullable for s in rhs):
                    nullable.add(lhs)
                    changed = True
        return frozenset(nullable)

    def productive_nonterminals(self) -> FrozenSet[str]:
        """
        Non-terminals that derive at least one terminal word (fixed point).

        Complexity
        ----------
        O(|N| · |P|).
        """
        productive: Set[str] = set()
        changed = True
        while changed:
            changed = False
            for lhs, rhs in self._cf_rules():
                if lhs not in productive and all(
                        s in productive or s in self.terminals for s in rhs):
                    productive.add(lhs)
                    changed = True
        return frozenset(productive)

    def accessible_nonterminals(self) -> FrozenSet[str]:
        """
        Non-terminals that appear in a sentential form derived from S.

        Complexity
        ----------
        O(|P|).
        """
        seen = {self.start}
        stack = [self.start]
        while stack:
            a = stack.pop()
            for rhs in self.rules(a):
                for s in rhs:
                    if s in self.nonterminals and s not in seen:
                        seen.add(s)
                        stack.append(s)
        return frozenset(seen)

    def is_empty(self) -> bool:
        """True iff the language is empty (the axiom is not productive)."""
        return self.start not in self.productive_nonterminals()

    # ------------------------------------------------------------------ #
    # Parsing
    # ------------------------------------------------------------------ #
    def _parser(self) -> EarleyParser:
        return EarleyParser(self._cf_rules(), self.start, self.nonterminals,
                            self.nullable_nonterminals())

    def accepts(self, word: str) -> bool:
        """
        Membership test with Earley's algorithm (exact for every
        context-free grammar).

        Complexity
        ----------
        O(|w|³).
        """
        return self._parser().recognize(word)

    def parse(self, word: str) -> Optional[ParseTree]:
        """
        A derivation tree of ``word`` (item 56), or None.

        Complexity
        ----------
        O(|w|³) for the chart, plus the reconstruction of the tree.
        """
        return self._parser().parse(word)

    def leftmost_derivation(self, word: str) -> Optional[List[Form]]:
        """Leftmost derivation of ``word`` (list of sentential forms)."""
        tree = self.parse(word)
        return tree.leftmost_derivation() if tree else None

    def rightmost_derivation(self, word: str) -> Optional[List[Form]]:
        """Rightmost derivation of ``word`` (list of sentential forms)."""
        tree = self.parse(word)
        return tree.rightmost_derivation() if tree else None

    def derivation_string(self, word: str) -> Optional[str]:
        """Leftmost derivation ``S ⇒ ... ⇒ word`` as text, or None."""
        tree = self.parse(word)
        return tree.leftmost_derivation_string() if tree else None

    # ------------------------------------------------------------------ #
    # Transformations
    # ------------------------------------------------------------------ #
    def _fresh(self, base: str, taken: Set[str]) -> str:
        name, i = base, 1
        while name in taken or name in self.terminals:
            name = f"{base}{i}"
            i += 1
        taken.add(name)
        return name

    def remove_useless(self) -> "ContextFreeGrammar":
        """
        Remove the useless symbols: first the non-productive non-terminals,
        then the inaccessible ones (this order matters). The language is
        unchanged.

        Complexity
        ----------
        O(|N| · |P|).

        Examples
        --------
        >>> g = ContextFreeGrammar.from_string("S -> a | A\\nA -> aA\\nB -> b")
        >>> print(g.remove_useless())
        S → a
        """
        productive = self.productive_nonterminals()
        if self.start not in productive:
            return self._with([], extra_nonterminals=[self.start])
        kept = [p for p in self.productions
                if all(s in productive or s in self.terminals for s in p.lhs + p.rhs)]
        step = self._with(kept)
        accessible = step.accessible_nonterminals()
        return self._with([p for p in kept if p.lhs[0] in accessible])

    def remove_epsilon(self) -> "ContextFreeGrammar":
        """
        Remove the ε-productions. Each production is copied with every
        possible omission of its nullable non-terminals; if ε belongs to
        the language, a new axiom ``S0 → S | ε`` is created.

        Complexity
        ----------
        O(|P| · 2^k) where k is the maximal number of nullable symbols in
        a right-hand side.
        """
        nullable = self.nullable_nonterminals()
        new = []
        for lhs, rhs in self._cf_rules():
            options = [((s,), ()) if s in nullable else ((s,),) for s in rhs]
            for choice in cartesian(*options):
                body = tuple(x for part in choice for x in part)
                if body:
                    new.append(Production((lhs,), body))
        start = self.start
        extra = []
        start_on_right = any(self.start in p.rhs for p in self.productions)
        if self.start in nullable and not start_on_right:
            new.append(Production((self.start,), ()))
        elif self.start in nullable:
            taken = set(self.nonterminals)
            start = self._fresh(f"{self.start}0", taken)
            new.append(Production((start,), (self.start,)))
            new.append(Production((start,), ()))
            extra.append(start)
        return self._with(new, start=start, extra_nonterminals=extra)

    def remove_unit(self) -> "ContextFreeGrammar":
        """
        Remove the unit productions ``A → B``: for each pair (A, B) with
        ``A ⇒* B`` by unit productions, A receives the non-unit productions
        of B.

        Complexity
        ----------
        O(|N|² · |P|).
        """
        def is_unit(rhs: Form) -> bool:
            return len(rhs) == 1 and rhs[0] in self.nonterminals

        new = []
        for a in sorted(self.nonterminals):
            reach = {a}
            stack = [a]
            while stack:
                x = stack.pop()
                for rhs in self.rules(x):
                    if is_unit(rhs) and rhs[0] not in reach:
                        reach.add(rhs[0])
                        stack.append(rhs[0])
            for b in sorted(reach):
                for rhs in self.rules(b):
                    if not is_unit(rhs):
                        new.append(Production((a,), rhs))
        return self._with(new)

    def simplify(self, epsilon: bool = False, unit: bool = False) -> "ContextFreeGrammar":
        """
        Equivalent, simpler grammar (the original is not modified). Always
        removes the useless non-terminals (non-productive, then
        inaccessible) and duplicate productions; optionally the
        ε-productions (``epsilon=True``, ε kept only for the axiom) and the
        unit productions (``unit=True``).

        Complexity
        ----------
        Polynomial (see the individual transformations).

        Examples
        --------
        >>> g = ContextFreeGrammar.from_string("S -> A | aS\\nA -> B | ε\\nB -> bB")
        >>> print(g.simplify())
        S → A | aS
        A → ε
        >>> print(g.simplify(epsilon=True, unit=True))
        S0 → aS | a | ε
        S → aS | a
        """
        g = self.remove_useless()
        if epsilon:
            g = g.remove_epsilon().remove_useless()
        if unit:
            g = g.remove_unit().remove_useless()
        return g

    def to_cnf(self) -> "ContextFreeGrammar":
        """
        Chomsky normal form: every production is ``A → BC`` or ``A → a``
        (plus ``S → ε`` if ε is in the language, S not on a right-hand
        side). Steps: new axiom, ε removal, unit removal, useless symbols,
        terminals isolated (``T_a → a``), long rules split in binary rules.

        Complexity
        ----------
        Polynomial (quadratic growth of the grammar in the worst case).

        Examples
        --------
        >>> g = ContextFreeGrammar.from_string("S -> aSb | ab")
        >>> cnf = g.to_cnf()
        >>> cnf.is_cnf(), cnf.accepts('aabb'), cnf.accepts('aab')
        (True, True, False)
        """
        taken = set(self.nonterminals)
        start0 = self._fresh(f"{self.start}0", taken)
        g = self._with(list(self.productions) + [Production((start0,), (self.start,))],
                       start=start0, extra_nonterminals=[start0])
        g = g.remove_epsilon().remove_unit().remove_useless()
        taken = set(g.nonterminals)
        terminal_nt: Dict[str, str] = {}
        rules: List[Production] = []
        for lhs, rhs in g._cf_rules():
            if len(rhs) >= 2:
                body = []
                for s in rhs:
                    if s in g.terminals:
                        if s not in terminal_nt:
                            terminal_nt[s] = self._fresh(f"T_{s}", taken)
                        body.append(terminal_nt[s])
                    else:
                        body.append(s)
                rhs = tuple(body)
            while len(rhs) > 2:
                head = self._fresh("X", taken)
                rules.append(Production((lhs,), (rhs[0], head)))
                lhs, rhs = head, rhs[1:]
            rules.append(Production((lhs,), rhs))
        rules += [Production((nt,), (t,)) for t, nt in terminal_nt.items()]
        nonterminals = {p.lhs[0] for p in rules} | {g.start}
        return ContextFreeGrammar(nonterminals, self.terminals, rules, g.start)

    def is_cnf(self) -> bool:
        """True if the grammar is in Chomsky normal form."""
        start_on_right = any(self.start in p.rhs for p in self.productions)
        for lhs, rhs in self._cf_rules():
            if len(rhs) == 2 and all(s in self.nonterminals for s in rhs):
                continue
            if len(rhs) == 1 and rhs[0] in self.terminals:
                continue
            if not rhs and lhs == self.start and not start_on_right:
                continue
            return False
        return True

    def cyk(self, word: str) -> Tuple[bool, Dict[Tuple[int, int], FrozenSet[str]]]:
        """
        Cocke-Younger-Kasami algorithm (on the Chomsky normal form).

        Returns
        -------
        (bool, table)
            ``table[(i, l)]`` = non-terminals deriving ``word[i:i+l]``.

        Complexity
        ----------
        O(|w|³ · |P|).
        """
        g = self if self.is_cnf() else self.to_cnf()
        n = len(word)
        if n == 0:
            return () in g.rules(g.start), {}
        table: Dict[Tuple[int, int], Set[str]] = {}
        for i, a in enumerate(word):
            table[(i, 1)] = {lhs for lhs, rhs in g._cf_rules() if rhs == (a,)}
        for length in range(2, n + 1):
            for i in range(n - length + 1):
                cell = set()
                for k in range(1, length):
                    left, right = table[(i, k)], table[(i + k, length - k)]
                    for lhs, rhs in g._cf_rules():
                        if len(rhs) == 2 and rhs[0] in left and rhs[1] in right:
                            cell.add(lhs)
                table[(i, length)] = cell
        frozen = {k: frozenset(v) for k, v in table.items()}
        return g.start in frozen[(0, n)], frozen

    # ------------------------------------------------------------------ #
    # Regular expressions (substitution + Arden)
    # ------------------------------------------------------------------ #
    def _dependency_components(self) -> List[List[str]]:
        """
        Groups of mutually recursive non-terminals, in an order where each
        group only depends on the groups before it.
        """
        uses = {a: {s for rhs in self.rules(a) for s in rhs if s in self.nonterminals}
                for a in self.nonterminals}
        reach: Dict[str, Set[str]] = {}
        for a in self.nonterminals:
            seen: Set[str] = set()
            stack = list(uses[a])
            while stack:
                x = stack.pop()
                if x not in seen:
                    seen.add(x)
                    stack.extend(uses[x])
            reach[a] = seen
        components: List[List[str]] = []
        done: Set[str] = set()
        for a in sorted(self.nonterminals):
            if a not in done:
                comp = sorted({a} | {b for b in reach[a] if a in reach[b]})
                done |= set(comp)
                components.append(comp)
        ordered: List[List[str]] = []
        solved: Set[str] = set()
        while components:
            for comp in components:
                if all(b in solved or b in comp for a in comp for b in reach[a]):
                    ordered.append(comp)
                    solved |= set(comp)
                    components.remove(comp)
                    break
        return ordered

    def to_regex_ast(self) -> Any:
        """
        Regular expression (AST) of the language, or None if it is empty.

        The non-terminals are solved group by group (groups of mutually
        recursive non-terminals, the groups they use first). Inside a
        group, every production must be *right-linear relative to the
        group* (``X → α Y`` with Y in the group, α using only solved
        symbols) — then Arden's lemma ``X = A·X + B ⇒ X = A*·B`` applies —
        or every production must be left-linear relative to the group
        (solved on the mirror image). Otherwise the grammar is not
        « strongly regular » and :class:`NotStronglyRegularError` is raised
        (the language may even be non-regular, e.g. ``S → aSb | ε``).

        Complexity
        ----------
        O(|N|³) operations on expressions.

        Examples
        --------
        >>> g = ContextFreeGrammar.from_string("S -> AB | aA\\nA -> a\\nB -> b")
        >>> str(g.to_regex_ast())
        'aa|ab'
        """
        from ..equations.arden import Equation, LinearSystem
        from ..regex.ast import EMPTY, EPS, concat, reverse, symbol, union

        g = self.remove_useless()
        if g.is_empty():
            return None
        solved: Dict[str, Any] = {}
        for comp in g._dependency_components():
            members = set(comp)

            def value(s: str) -> Any:
                return solved[s] if s in solved else symbol(s)

            def recursive_positions(rhs: Form) -> List[int]:
                return [i for i, s in enumerate(rhs) if s in members]

            bodies = [rhs for x in comp for rhs in g.rules(x)]
            right_ok = all(recursive_positions(r) in ([], [len(r) - 1]) for r in bodies)
            left_ok = all(recursive_positions(r) in ([], [0]) for r in bodies)
            if not (right_ok or left_ok):
                raise NotStronglyRegularError(
                    f"the non-terminals {comp} are neither right-linear nor "
                    "left-linear relative to each other")
            mirror = not right_ok
            equations = []
            for a in comp:
                coefficients: Dict[str, Any] = {}
                constant = EMPTY
                for rhs in g.rules(a):
                    body = list(reversed(rhs)) if mirror else list(rhs)
                    if body and body[-1] in members:
                        word = concat(EPS, *(value(s) for s in body[:-1]))
                        if mirror:
                            word = reverse(word)
                        coefficients[body[-1]] = union(coefficients.get(body[-1], EMPTY), word)
                    else:
                        word = concat(EPS, *(value(s) for s in body))
                        if mirror:
                            word = reverse(word)
                        constant = union(constant, word)
                equations.append(Equation(a, coefficients, constant))
            solution = LinearSystem(equations, target=comp[0]).solve()
            for a in comp:
                solved[a] = reverse(solution[a]) if mirror else solution[a]
        return solved[g.start].simplify()

    def to_regex(self) -> Optional[str]:
        """
        Regular expression of the language as text (automata-lib syntax),
        or None if the language is empty. See :meth:`to_regex_ast`.

        Examples
        --------
        >>> Grammar.from_string("S -> aS | b").to_regex()
        'a*b'
        """
        r = self.to_regex_ast()
        return None if r is None else str(r)

    def to_nfa(self) -> Any:
        """
        NFA of the language: direct construction for a regular grammar,
        otherwise :meth:`to_regex_ast` then Thompson's construction.

        Raises
        ------
        NotStronglyRegularError
        """
        from ..regex.thompson import thompson

        r = self.to_regex_ast()
        if r is None:
            from ..fa.nfa import ExtendedNFA

            return ExtendedNFA(states={"q0"}, input_symbols=set(self.terminals),
                               transitions={"q0": {}}, initial_state="q0",
                               final_states=set())
        return thompson(r, self.terminals)

    # ------------------------------------------------------------------ #
    # Push-down automaton
    # ------------------------------------------------------------------ #
    def to_pda(self) -> Any:
        """
        Equivalent push-down automaton (automata-lib ``NPDA``, accepting
        by empty stack) with a single state ``q``:

        * ``(ε, A) → push α`` for each production ``A → α`` (expand);
        * ``(a, a) → pop`` for each terminal ``a`` (match).

        The stack initially contains the axiom.

        Returns
        -------
        ExtendedNPDA

        Complexity
        ----------
        O(|P| + |T|).
        """
        from ..pda import ExtendedNPDA

        transitions: Dict[str, Dict[str, Set[Tuple[str, Any]]]] = {"": {}}
        for lhs, rhs in self._cf_rules():
            push: Any = rhs if len(rhs) != 1 else rhs[0]
            if not rhs:
                push = ""
            transitions[""].setdefault(lhs, set()).add(("q", push))
        for t in self.terminals:
            transitions[t] = {t: {("q", "")}}
        return ExtendedNPDA(
            states={"q"},
            input_symbols=set(self.terminals),
            stack_symbols=set(self.terminals) | set(self.nonterminals),
            transitions={"q": transitions},
            initial_state="q",
            initial_stack_symbol=self.start,
            final_states=set(),
            acceptance_mode="empty_stack",
        )


class RegularGrammar(ContextFreeGrammar):
    """
    Regular grammar (right-linear or left-linear) — item 55.

    Examples
    --------
    >>> g = Grammar.from_string("S -> aS | bA\\nA -> bA | ε")
    >>> type(g).__name__
    'RegularGrammar'
    >>> n = g.to_nfa()
    >>> n.accepts('aabb'), n.accepts('aba')
    (True, False)
    """

    def _validate(self) -> None:
        super()._validate()
        if not self.is_regular():
            raise ValueError("a regular grammar must be right-linear or left-linear")

    def to_nfa(self) -> Any:
        """
        NFA of the grammar (item 55, grammar → automaton).

        Right-linear: one state per non-terminal plus a final state ``F``;
        ``A → w B`` becomes a path reading ``w`` from A to B (intermediate
        states when |w| > 1, an ε-transition when w is empty), ``A → w``
        a path from A to F. Left-linear: the right-linear grammar of the
        mirror language is converted, then the automaton is reversed.

        Returns
        -------
        ExtendedNFA

        Complexity
        ----------
        O(Σ |rhs|) states and transitions.
        """
        from ..fa.nfa import ExtendedNFA
        from ..utils.ordering import EPSILON

        if not self.is_right_linear():
            mirror = RegularGrammar(
                self.nonterminals, self.terminals,
                [Production(p.lhs, tuple(reversed(p.rhs))) for p in self.productions],
                self.start)
            return mirror.to_nfa().reverse()

        final = "F"
        while final in self.nonterminals:
            final += "'"
        transitions: Dict[str, Dict[str, Set[str]]] = {nt: {} for nt in self.nonterminals}
        transitions[final] = {}
        counter = [0]

        def arc(p: str, a: str, q: str) -> None:
            transitions.setdefault(p, {}).setdefault(a, set()).add(q)

        for lhs, rhs in self._cf_rules():
            if rhs and rhs[-1] in self.nonterminals:
                word, target = rhs[:-1], rhs[-1]
            else:
                word, target = rhs, final
            if not word:
                arc(lhs, EPSILON, target)
                continue
            current = lhs
            for i, a in enumerate(word):
                if i == len(word) - 1:
                    arc(current, a, target)
                else:
                    counter[0] += 1
                    nxt = f"{lhs}_{counter[0]}"
                    transitions.setdefault(nxt, {})
                    arc(current, a, nxt)
                    current = nxt
        return ExtendedNFA(
            states=set(transitions),
            input_symbols=set(self.terminals),
            transitions=transitions,
            initial_state=self.start,
            final_states={final},
        )
