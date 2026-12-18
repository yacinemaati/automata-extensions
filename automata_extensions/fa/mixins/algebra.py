"""
AlgebraMixin: the algebraic side of regular languages (items 30, 59–62).

* **Myhill–Nerode** (item 59): two words u, v are equivalent for L when
  ``u⁻¹L = v⁻¹L``; the classes are in bijection with the states of the
  minimal complete DFA (each class is named by its shortest word).
* **Residuals** (item 60): ``u⁻¹L = {w | uw ∈ L}``; the residual automaton
  has one state per residual, ``u⁻¹L --a--> (ua)⁻¹L``.
* **Morphisms** (item 61): maps between the states of two automata that
  respect the transitions (and the initial/final states); quotients by a
  map; projection (relabelling/erasing letters).
* **Monoids** (item 62): the transition monoid of a complete DFA is the
  set of maps ``Q → Q`` induced by the words; for the minimal DFA it is
  the syntactic monoid of the language.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, Hashable, List, Mapping, Optional, Tuple

from ...utils.ordering import EPSILON, sorted_states, state_label

State = Hashable
Transformation = Tuple[State, ...]


def _word(w: str) -> str:
    return w if w else "ε"


# ---------------------------------------------------------------------- #
# Myhill–Nerode partition
# ---------------------------------------------------------------------- #
@dataclass(frozen=True)
class MyhillNerodeClass:
    """
    One class of the Myhill–Nerode equivalence.

    Attributes
    ----------
    representative : str
        Shortest word of the class (smallest in the radix order).
    state : hashable
        Corresponding state of the minimal complete DFA.
    accepting : bool
        True if the words of the class belong to L.
    """

    representative: str
    state: Any
    accepting: bool

    def __str__(self) -> str:
        return f"[{_word(self.representative)}]"


class MyhillNerodePartition:
    """
    The Myhill–Nerode partition of Σ* for a regular language L.

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedDFA
    >>> d = ExtendedDFA.from_regex('(a|b)*ab', input_symbols={'a', 'b'})
    >>> p = d.myhill_nerode_partition()
    >>> p.index, [str(c) for c in p.classes]
    (3, ['[ε]', '[a]', '[ab]'])
    >>> str(p.class_of('bbaba'))
    '[a]'
    >>> p.equivalent('ab', 'aab'), p.equivalent('a', 'ab')
    (True, False)
    """

    def __init__(self, dfa: Any) -> None:
        self.dfa = dfa
        reps = _shortest_access_words(dfa)
        self.classes: List[MyhillNerodeClass] = sorted(
            (MyhillNerodeClass(w, q, q in dfa.final_states) for q, w in reps.items()),
            key=lambda c: (len(c.representative), c.representative))
        self._by_state = {c.state: c for c in self.classes}

    @property
    def index(self) -> int:
        """Number of classes (= number of states of the minimal complete DFA)."""
        return len(self.classes)

    def class_of(self, word: str) -> MyhillNerodeClass:
        """The class of a word."""
        q = self.dfa.initial_state
        for a in word:
            q = self.dfa.transitions[q][a]
        return self._by_state[q]

    def equivalent(self, u: str, v: str) -> bool:
        """True iff ``u ≡_L v`` (``u⁻¹L = v⁻¹L``)."""
        return self.class_of(u) == self.class_of(v)

    def separating_suffix(self, u: str, v: str) -> Optional[str]:
        """
        A shortest suffix w such that exactly one of uw, vw is in L
        (None if u and v are equivalent).
        """
        start = (self.class_of(u).state, self.class_of(v).state)
        seen = {start: ""}
        queue = deque([start])
        finals = self.dfa.final_states
        while queue:
            p, q = queue.popleft()
            if (p in finals) != (q in finals):
                return seen[(p, q)]
            for a in sorted(self.dfa.input_symbols):
                nxt = (self.dfa.transitions[p][a], self.dfa.transitions[q][a])
                if nxt not in seen:
                    seen[nxt] = seen[(p, q)] + a
                    queue.append(nxt)
        return None

    def table(self) -> str:
        """Text table: class, representative, in L?, successors per letter."""
        symbols = sorted(self.dfa.input_symbols)
        head = "class  | in L | " + " | ".join(f"·{a}" for a in symbols)
        lines = [head, "-" * len(head)]
        for c in self.classes:
            succ = [str(self._by_state[self.dfa.transitions[c.state][a]]) for a in symbols]
            lines.append(f"{str(c):<6} | {'yes' if c.accepting else 'no ':<4} | "
                         + " | ".join(succ))
        return "\n".join(lines)

    def __str__(self) -> str:
        return "{" + ", ".join(map(str, self.classes)) + "}"

    def __len__(self) -> int:
        return self.index


def _shortest_access_words(dfa: Any) -> Dict[Any, str]:
    """BFS in alphabetical order: the radix-smallest word reaching each state."""
    words = {dfa.initial_state: ""}
    queue = deque([dfa.initial_state])
    symbols = sorted(dfa.input_symbols)
    while queue:
        q = queue.popleft()
        for a in symbols:
            r = dfa.transitions.get(q, {}).get(a)
            if r is not None and r not in words:
                words[r] = words[q] + a
                queue.append(r)
    return words


# ---------------------------------------------------------------------- #
# Transition monoid
# ---------------------------------------------------------------------- #
class TransitionMonoid:
    """
    The transition monoid of a complete DFA: the maps ``f_w : Q → Q``,
    ``f_w(q) = δ(q, w)``, for every word w, with ``f_u · f_v = f_uv``.

    Each element is stored as a tuple (image of each state, in a fixed
    order) and named by its shortest word. Computed by BFS from the
    identity ``f_ε``, multiplying on the right by the letters.

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedDFA
    >>> d = ExtendedDFA(states={0, 1, 2}, input_symbols={'a'},
    ...     transitions={0: {'a': 1}, 1: {'a': 2}, 2: {'a': 0}},
    ...     initial_state=0, final_states={0})
    >>> m = d.syntactic_monoid()
    >>> len(m), m.elements_words()
    (3, ['ε', 'a', 'aa'])
    >>> m.multiply('aa', 'aa'), m.is_group(), m.is_aperiodic()
    ('a', True, False)
    """

    def __init__(self, dfa: Any) -> None:
        if not dfa.is_complete() or not dfa.is_deterministic():
            dfa = dfa.determinize().complete()
        self.dfa = dfa
        self.states: List[State] = sorted_states(dfa.states)
        self._index = {q: i for i, q in enumerate(self.states)}
        self.symbols: List[str] = sorted(dfa.input_symbols)
        self.letter: Dict[str, Transformation] = {
            a: tuple(dfa.transitions[q][a] for q in self.states) for a in self.symbols}
        identity = tuple(self.states)
        self.word_of: Dict[Transformation, str] = {identity: ""}
        self.order: List[Transformation] = [identity]
        queue = deque([identity])
        while queue:
            f = queue.popleft()
            for a in self.symbols:
                g = self.compose(f, self.letter[a])
                if g not in self.word_of:
                    self.word_of[g] = self.word_of[f] + a
                    self.order.append(g)
                    queue.append(g)
        self.identity = identity

    # -- basic operations ----------------------------------------------- #
    def compose(self, f: Transformation, g: Transformation) -> Transformation:
        """``f · g``: first f, then g (``f_u · f_v = f_uv``)."""
        return tuple(g[self._index[x]] for x in f)

    def element(self, word: str) -> Transformation:
        """The transformation ``f_w`` of a word."""
        f = self.identity
        for a in word:
            f = self.compose(f, self.letter[a])
        return f

    def name(self, f: Transformation) -> str:
        """Shortest word of an element (``ε`` for the identity)."""
        return _word(self.word_of[f])

    def multiply(self, u: str, v: str) -> str:
        """Product of the classes of u and v, given by its shortest word."""
        return self.name(self.element(u + v))

    def __len__(self) -> int:
        return len(self.order)

    def __iter__(self):  # noqa: ANN204
        return iter(self.order)

    def elements_words(self) -> List[str]:
        """Shortest word of each element (in BFS order)."""
        return [self.name(f) for f in self.order]

    # -- structure ------------------------------------------------------- #
    def idempotents(self) -> List[str]:
        """Elements e with ``e·e = e``."""
        return [self.name(f) for f in self.order if self.compose(f, f) == f]

    def is_commutative(self) -> bool:
        """True iff ``f·g = g·f`` for all elements."""
        return all(self.compose(f, g) == self.compose(g, f)
                   for f in self.order for g in self.order)

    def is_aperiodic(self) -> bool:
        """
        True iff every element satisfies ``f^n = f^(n+1)`` for some n
        (Schützenberger: L is star-free iff its syntactic monoid is
        aperiodic).
        """
        for f in self.order:
            powers = [f]
            while True:
                nxt = self.compose(powers[-1], f)
                if nxt == powers[-1]:
                    break
                if nxt in powers:
                    return False
                powers.append(nxt)
        return True

    def is_group(self) -> bool:
        """True iff every element is a permutation of the states."""
        return all(len(set(f)) == len(f) for f in self.order)

    def relations(self) -> List[Tuple[str, str]]:
        """
        Defining relations ``ua = v`` found by the BFS (u·a gives an element
        already named by the shorter word v).
        """
        rels = []
        for f in self.order:
            for a in self.symbols:
                g = self.compose(f, self.letter[a])
                w = self.word_of[f] + a
                if self.word_of[g] != w:
                    rels.append((w, _word(self.word_of[g])))
        return rels

    def cayley_table(self) -> str:
        """Multiplication table (row · column), elements named by words."""
        names = self.elements_words()
        width = max(len(n) for n in names) + 1
        lines = [" " * width + "| " + " ".join(n.ljust(width) for n in names),
                 "-" * (width + 2 + (width + 1) * len(names))]
        for f in self.order:
            row = [self.name(self.compose(f, g)).ljust(width) for g in self.order]
            lines.append(self.name(f).ljust(width) + "| " + " ".join(row))
        return "\n".join(lines)

    def transformations_table(self) -> str:
        """Each element as the list of images of the states."""
        head = "word | " + " ".join(state_label(q) for q in self.states)
        lines = [head, "-" * len(head)]
        for f in self.order:
            lines.append(f"{self.name(f):<4} | " + " ".join(state_label(x) for x in f))
        return "\n".join(lines)

    def accepting_elements(self) -> List[str]:
        """Elements f with ``f(q0) ∈ F`` (they recognise L: L = φ⁻¹(P))."""
        q0 = self._index[self.dfa.initial_state]
        return [self.name(f) for f in self.order if f[q0] in self.dfa.final_states]

    def __str__(self) -> str:
        return "{" + ", ".join(self.elements_words()) + "}"


class SyntacticMonoid(TransitionMonoid):
    """Transition monoid of the *minimal* complete DFA of a language."""


# ---------------------------------------------------------------------- #
# The mixin
# ---------------------------------------------------------------------- #
class AlgebraMixin:
    """Myhill–Nerode, residuals, morphisms, monoids."""

    __slots__ = ()

    def _minimal_complete_dfa(self) -> Any:
        """Minimal *complete* DFA with states renamed q0, q1, ... (BFS)."""
        return self.determinize().complete().minimize().rename_states()

    # -- Myhill–Nerode (items 30, 59) ------------------------------------ #
    def myhill_nerode_partition(self) -> MyhillNerodePartition:
        """
        The Myhill–Nerode partition of Σ* induced by the language.

        Complexity
        ----------
        Determinisation + minimisation, then O(|Q|·|Σ|).
        """
        self._require_word_automaton("myhill_nerode_partition")
        return MyhillNerodePartition(self._minimal_complete_dfa())

    def myhill_nerode_classes(self) -> List[str]:
        """
        Shortest representative word of each Myhill–Nerode class.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> ExtendedDFA.from_regex('ab*').myhill_nerode_classes()
        ['ε', 'a', 'b']
        """
        return [_word(c.representative) for c in self.myhill_nerode_partition().classes]

    def myhill_nerode_index(self) -> int:
        """Number of classes (= states of the minimal complete DFA)."""
        return self.myhill_nerode_partition().index

    # -- Residuals (item 60) --------------------------------------------- #
    def residuals(self) -> Dict[str, Any]:
        """
        The distinct residuals ``u⁻¹L`` of the language, each as an
        ``ExtendedDFA``, indexed by the shortest word u.

        Complexity
        ----------
        O(|Q|²·|Σ|) after minimisation.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> r = ExtendedDFA.from_regex('ab*').residuals()
        >>> sorted(r)
        ['', 'a', 'b']
        >>> r['a'].accepts('bbb'), r['b'].is_empty()
        (True, True)
        """
        dfa = self._minimal_complete_dfa()
        return {u: dfa.left_quotient_word(u).minimize()
                for u in _shortest_access_words(dfa).values()}

    def residual_automaton(self, names: str = "index") -> Any:
        """
        Automaton whose states are the residuals of the language:
        ``u⁻¹L --a--> (ua)⁻¹L``, initial ``ε⁻¹L = L``, final the residuals
        containing ε. It is the minimal complete DFA (Myhill–Nerode).

        Parameters
        ----------
        names : {'index', 'words'}
            ``'index'``: states q0, q1, ... (BFS order);
            ``'words'``: states named ``u⁻¹L`` (``L`` for u = ε).

        Complexity
        ----------
        Determinisation + minimisation.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA.from_regex('ab*')
        >>> sorted(d.residual_automaton().states)
        ['q0', 'q1', 'q2']
        >>> sorted(d.residual_automaton(names='words').states)
        ['L', 'a⁻¹L', 'b⁻¹L']
        """
        dfa = self._minimal_complete_dfa()
        if names == "index":
            return dfa
        if names != "words":
            raise ValueError("names must be 'index' or 'words'")
        words = _shortest_access_words(dfa)
        label = {q: (f"{u}⁻¹L" if u else "L") for q, u in words.items()}
        return dfa.rename_states(label)

    # -- Morphisms (item 61) --------------------------------------------- #
    def is_morphism_to(self, other: Any, state_map: Mapping[State, State],
                       strict: bool = True) -> bool:
        """
        Test if ``state_map`` is an automaton morphism from self to other:
        ``h(q0) = q0'``, ``p --a--> q`` implies ``h(p) --a--> h(q)``, and
        ``q ∈ F ⇔ h(q) ∈ F'`` (with ``strict=False``: only ``⇒``).

        A morphism implies L(self) ⊆ L(other); with ``strict`` (finals
        reflected) between complete DFAs, the languages are equal.

        Complexity
        ----------
        O(|E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={'a'},
        ...     transitions={0: {'a': 1}, 1: {'a': 2}, 2: {'a': 3}, 3: {'a': 0}},
        ...     initial_state=0, final_states={0, 2})
        >>> m = d.minimize().rename_states()
        >>> d.is_morphism_to(m, {0: 'q0', 1: 'q1', 2: 'q0', 3: 'q1'})
        True
        """
        other = _as_extended(other)
        if set(state_map) != set(self.states):
            return False
        if any(state_map[q] not in other.states for q in self.states):
            return False
        if state_map[self.initial_state] != other.initial_state:
            return False
        for q in self.states:
            in_f, image_f = q in self.final_states, state_map[q] in other.final_states
            if (in_f and not image_f) or (strict and image_f and not in_f):
                return False
        delta_other = other._delta()
        for p, a, q in self._edges():
            if state_map[q] not in delta_other.get(state_map[p], {}).get(a, frozenset()):
                return False
        return True

    def find_morphism_to(self, other: Any, strict: bool = True) -> Optional[Dict[State, State]]:
        """
        A morphism from self to a *deterministic* automaton ``other``, or
        None. For deterministic targets the morphism is forced: it is
        built by a simultaneous traversal from the initial states.

        Complexity
        ----------
        O(|E|).
        """
        other = _as_extended(other)
        if not other.is_deterministic():
            raise ValueError("the target automaton must be deterministic")
        delta_other = other._delta()
        mapping = {self.initial_state: other.initial_state}
        queue = deque([self.initial_state])
        delta = self._delta()
        while queue:
            p = queue.popleft()
            for a, targets in delta.get(p, {}).items():
                image = delta_other.get(mapping[p], {}).get(a)
                if not image:
                    return None
                (hq,) = tuple(image)
                for q in targets:
                    if q in mapping and mapping[q] != hq:
                        return None
                    if q not in mapping:
                        mapping[q] = hq
                        queue.append(q)
        if set(mapping) != set(self.states):
            return None  # inaccessible states: no constraint, not a total map
        return mapping if self.is_morphism_to(other, mapping, strict) else None

    def quotient_by(self, state_map: Mapping[State, State]) -> Any:
        """
        Merge the states according to ``state_map`` (state → class name).
        The result is an NFA if the merge is not compatible with the
        transitions (it is a DFA when the map is a congruence, as in
        minimisation). The language can only grow: L(self) ⊆ L(quotient).

        Complexity
        ----------
        O(|E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1', '2'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '2'}, '2': {'a': '0'}},
        ...     initial_state='0', final_states={'0'})
        >>> sorted(d.quotient_by({'0': '0', '1': '0', '2': '2'}).states)
        ['0', '2']
        """
        self._require_word_automaton("quotient_by")
        h = {q: state_map.get(q, q) for q in self.states}
        transitions: Dict[State, Dict[str, set]] = {h[q]: {} for q in self.states}
        for p, a, q in self._edges():
            transitions[h[p]].setdefault(a, set()).add(h[q])
        finals = {h[q] for q in self.final_states}
        deterministic = all(a != EPSILON and len(t) == 1
                            for m in transitions.values() for a, t in m.items())
        if deterministic:
            table = {p: {a: next(iter(t)) for a, t in m.items()} for p, m in transitions.items()}
            return self._new_dfa(transitions, self.input_symbols, table,
                                 h[self.initial_state], finals)
        return self._new_nfa(transitions, self.input_symbols, transitions,
                             h[self.initial_state], finals)

    def project(self, symbol_map: Mapping[str, Optional[str]]) -> Any:
        """
        Image of the language by a letter-to-letter morphism of words:
        each letter a becomes ``symbol_map[a]``, or ε if it maps to None
        (letters absent from the map are kept). Returns an NFA.

        Complexity
        ----------
        O(|E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA.from_regex('(ab)*', input_symbols={'a', 'b'})
        >>> p = d.project({'a': 'x', 'b': None})
        >>> p.accepts('xxx'), sorted(p.input_symbols)
        (True, ['x'])
        """
        self._require_word_automaton("project")
        image = {a: symbol_map.get(a, a) for a in self.input_symbols}
        transitions: Dict[State, Dict[str, set]] = {q: {} for q in self.states}
        for p, a, q in self._edges():
            b = EPSILON if a == EPSILON else (image[a] if image[a] is not None else EPSILON)
            transitions[p].setdefault(b, set()).add(q)
        alphabet = {b for b in image.values() if b is not None}
        return self._new_nfa(self.states, alphabet, transitions,
                             self.initial_state, self.final_states)

    def inverse_project(self, symbol_map: Mapping[str, str]) -> Any:
        """
        Inverse image ``h⁻¹(L)`` by a letter-to-letter morphism
        ``h : Γ → Σ`` (``symbol_map[c] = h(c)``): reading c does what
        reading h(c) did. Regular languages are closed under inverse
        morphisms.

        Complexity
        ----------
        O(|Q|·|Γ|) on the determinised automaton.
        """
        dfa = self.determinize()
        table = {q: {} for q in dfa.states}
        for q in dfa.states:
            for c, a in symbol_map.items():
                if a in dfa.transitions.get(q, {}):
                    table[q][c] = dfa.transitions[q][a]
        return self._new_dfa(dfa.states, set(symbol_map), table,
                             dfa.initial_state, dfa.final_states)

    # -- Monoids (item 62) ----------------------------------------------- #
    def transition_monoid(self) -> TransitionMonoid:
        """
        Transition monoid of this automaton (determinised and completed
        first if necessary).

        Complexity
        ----------
        O(|M|·|Σ|·|Q|) where |M| <= |Q|^|Q| is the size of the monoid.
        """
        self._require_word_automaton("transition_monoid")
        return TransitionMonoid(self)

    def syntactic_monoid(self) -> SyntacticMonoid:
        """
        Syntactic monoid of the language: transition monoid of the minimal
        complete DFA. Its size does not depend on the automaton chosen to
        represent the language.

        Complexity
        ----------
        Minimisation + O(|M|·|Σ|·|Q|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> m = ExtendedDFA.from_regex('(ab)*', input_symbols={'a', 'b'}).syntactic_monoid()
        >>> len(m), m.is_aperiodic()
        (6, True)
        """
        self._require_word_automaton("syntactic_monoid")
        return SyntacticMonoid(self._minimal_complete_dfa())

    def is_star_free(self) -> bool:
        """
        True iff the language is star-free (Schützenberger's theorem:
        iff the syntactic monoid is aperiodic).
        """
        return self.syntactic_monoid().is_aperiodic()


def _as_extended(automaton: Any) -> Any:
    from .relations import other_as_extended

    return other_as_extended(automaton)


__all__ = [
    "AlgebraMixin",
    "MyhillNerodeClass",
    "MyhillNerodePartition",
    "SyntacticMonoid",
    "TransitionMonoid",
]
