"""
WordsMixin: words of the language and synchronised composition.

* shortest accepted words (without determinising the whole automaton);
* enumeration of the language in radix order (by length, then
  alphabetically);
* an accepting path of an NFA (execution trace of one successful run);
* the synchronised (parallel) product of two automata over different
  alphabets;
* aliases with the names of the reference documentation.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, FrozenSet, Hashable, Iterator, List, Optional, Tuple

from ...utils.ordering import EPSILON, sorted_states, state_label

State = Hashable


class WordsMixin:
    """Shortest words, enumeration, accepting paths, synchronised product."""

    __slots__ = ()

    # -- shortest words --------------------------------------------------- #
    def iter_shortest_words(self) -> Iterator[str]:
        """
        Yield the accepted words of minimal length, each once, in
        alphabetical order. The search explores sets of states level by
        level and stops at the first level containing a final state: it
        does not build the whole subset automaton.

        Complexity
        ----------
        O(n · |Σ| · |Q|²) where n is the length of the shortest words, plus
        the number of words produced.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> a = ExtendedNFA.from_regex('(a|b)*(ab|ba)(a|b)*', input_symbols={'a', 'b'})
        >>> list(a.iter_shortest_words())
        ['ab', 'ba']
        """
        self._require_word_automaton("iter_shortest_words")
        delta = self._delta()
        symbols = self._alphabet()
        finals = self.final_states
        # level[i] maps each reachable set of states to the words reaching it
        level: Dict[FrozenSet[State], List[str]] = {
            self._closure_with(delta, {self.initial_state}): [""]}
        seen = set(level)
        while level:
            accepting = sorted(w for S, ws in level.items() if S & finals for w in ws)
            if accepting:
                yield from accepting
                return
            nxt: Dict[FrozenSet[State], List[str]] = {}
            for S, words in level.items():
                for a in symbols:
                    T = self._step(delta, S, a)
                    if T and T not in seen:
                        nxt.setdefault(T, []).extend(w + a for w in words)
            # sets reached for the first time at this level; a set already
            # met earlier gives no new shortest word
            seen |= set(nxt)
            level = nxt

    def shortest_words(self, limit: Optional[int] = None) -> List[str]:
        """
        Accepted words of minimal length (``[]`` if the language is empty,
        ``['']`` if ε is accepted); at most ``limit`` of them.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> a = ExtendedNFA.from_regex('(a|b)(a|b)(a|b)', input_symbols={'a', 'b'})
        >>> len(a.shortest_words()), a.shortest_words(limit=3)
        (8, ['aaa', 'aab', 'aba'])
        """
        result = []
        for w in self.iter_shortest_words():
            if limit is not None and len(result) >= limit:
                break
            result.append(w)
        return result

    def shortest_word(self) -> Optional[str]:
        """The smallest accepted word in radix order, or None."""
        words = self.shortest_words(limit=1)
        return words[0] if words else None

    # -- enumeration ------------------------------------------------------ #
    def iter_words(self, max_length: Optional[int] = None) -> Iterator[str]:
        """
        Enumerate the language in radix order (length, then alphabetical
        order), up to ``max_length`` (unbounded if None and the language is
        infinite: use :func:`itertools.islice`).

        The words of length n are obtained from the useful part of the
        determinised automaton, so no dead branch is explored.

        Complexity
        ----------
        O(|output| · |Σ|) after determinisation.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> list(ExtendedDFA.from_regex('a*b').iter_words(3))
        ['b', 'ab', 'aab']
        """
        self._require_word_automaton("iter_words")
        dfa = self.determinize().trim()
        if dfa.is_empty():
            return
        symbols = sorted(dfa.input_symbols)
        layer: List[Tuple[str, State]] = [("", dfa.initial_state)]
        length = 0
        while layer and (max_length is None or length <= max_length):
            for word, q in layer:
                if q in dfa.final_states:
                    yield word
            layer = [(word + a, dfa.transitions[q][a])
                     for word, q in layer for a in symbols
                     if a in dfa.transitions.get(q, {})]
            length += 1

    def words(self, max_length: int) -> List[str]:
        """List of the accepted words of length <= ``max_length``."""
        return list(self.iter_words(max_length))

    # -- accepting path --------------------------------------------------- #
    def accepting_path(self, word: str) -> Optional[List[Tuple[State, str, State]]]:
        """
        One accepting run of ``word`` as a list of transitions
        ``(state, symbol, state)`` (ε-moves included, written ``''``), or
        None if the word is rejected. BFS on (state, position): the path
        found uses the fewest ε-moves.

        Complexity
        ----------
        O(|w| · |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> n = ExtendedNFA(states={0, 1, 2}, input_symbols={'a', 'b'},
        ...     transitions={0: {'a': {0, 1}}, 1: {'b': {2}}, 2: {}},
        ...     initial_state=0, final_states={2})
        >>> n.accepting_path('aab')
        [(0, 'a', 0), (0, 'a', 1), (1, 'b', 2)]
        """
        self._require_word_automaton("accepting_path")
        delta = self._delta()
        start = (self.initial_state, 0)
        parent: Dict[Tuple[State, int], Any] = {start: None}
        queue = deque([start])
        while queue:
            q, i = queue.popleft()
            if i == len(word) and q in self.final_states:
                path = []
                node = (q, i)
                while parent[node] is not None:
                    prev, symbol = parent[node]
                    path.append((prev[0], symbol, node[0]))
                    node = prev
                return path[::-1]
            moves = [(EPSILON, i)]
            if i < len(word):
                moves.append((word[i], i + 1))
            for symbol, j in moves:
                for r in sorted_states(delta.get(q, {}).get(symbol, ())):
                    if (r, j) not in parent:
                        parent[(r, j)] = ((q, i), symbol)
                        queue.append((r, j))
        return None

    def execution_trace(self, word: str) -> Optional[List[Tuple[State, str, State]]]:
        """
        Transitions ``(state, symbol, state)`` of the reading of ``word``:
        the unique run of a DFA (stopping where it blocks), one accepting
        run of an NFA (None if rejected).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1', '2'}, input_symbols={'a', 'b'},
        ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '2', 'b': '1'},
        ...                  '2': {'a': '2', 'b': '2'}},
        ...     initial_state='0', final_states={'2'})
        >>> d.execution_trace('aab')
        [('0', 'a', '1'), ('1', 'a', '2'), ('2', 'b', '2')]
        """
        if self._is_dfa():
            return [t for t in self.trace(word) if t[2] is not None]
        return self.accepting_path(word)

    # -- synchronised product -------------------------------------------- #
    def synchronized_product(
        self,
        other: Any,
        state_name: Optional[Callable[[State, State], Any]] = None,
        is_final: Optional[Callable[[State, State], bool]] = None,
    ) -> Any:
        """
        Parallel composition of two automata over possibly different
        alphabets. A letter common to both alphabets is a synchronisation
        point (both automata read it together); a letter of one alphabet
        only (and an ε-move) moves that automaton alone. The result is an
        NFA over the union of the alphabets whose states are the reachable
        pairs, named ``"(p,q)"`` by default; a pair is final when both
        states are (or when ``is_final(p, q)``).

        With equal alphabets it recognises the intersection; with disjoint
        alphabets, the shuffle product.

        Complexity
        ----------
        O(|Q1|·|Q2|·(|Σ1|+|Σ2|)) for the reachable part.

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedNFA
        >>> user = ExtendedNFA(states={'u0', 'u1', 'u2', 'u3'}, input_symbols={'p', 'b', 'r'},
        ...     transitions={'u0': {'p': {'u1'}}, 'u1': {'b': {'u2'}}, 'u2': {'r': {'u3'}}},
        ...     initial_state='u0', final_states={'u3'})
        >>> machine = ExtendedNFA(states={'m0', 'm1', 'm2', 'm3'}, input_symbols={'p', 'b', 'c'},
        ...     transitions={'m0': {'p': {'m1'}}, 'm1': {'b': {'m2'}}, 'm2': {'c': {'m3'}}},
        ...     initial_state='m0', final_states={'m3'})
        >>> system = user.synchronized_product(machine)
        >>> sorted(w for w in ['pbcr', 'pbrc', 'pcbr', 'pbr'] if system.accepts(w))
        ['pbcr', 'pbrc']
        """
        from .relations import other_as_extended

        other = other_as_extended(other)
        self._require_word_automaton("synchronized_product")
        if state_name is None:
            def state_name(p: State, q: State) -> str:
                return f"({state_label(p)},{state_label(q)})"
        if is_final is None:
            def is_final(p: State, q: State) -> bool:
                return p in self.final_states and q in other.final_states

        d1, d2 = self._delta(), other._delta()
        sigma1, sigma2 = set(self.input_symbols), set(other.input_symbols)
        start = (self.initial_state, other.initial_state)
        pairs = {start}
        queue = deque([start])
        moves: Dict[Tuple[State, State], Dict[str, set]] = {}
        while queue:
            p, q = queue.popleft()
            out: Dict[str, set] = {}
            for a in sorted(sigma1 | sigma2 | {EPSILON}):
                targets = set()
                if a == EPSILON:
                    targets |= {(r, q) for r in d1.get(p, {}).get(EPSILON, ())}
                    targets |= {(p, s) for s in d2.get(q, {}).get(EPSILON, ())}
                elif a in sigma1 and a in sigma2:
                    targets |= {(r, s) for r in d1.get(p, {}).get(a, ())
                                for s in d2.get(q, {}).get(a, ())}
                elif a in sigma1:
                    targets |= {(r, q) for r in d1.get(p, {}).get(a, ())}
                else:
                    targets |= {(p, s) for s in d2.get(q, {}).get(a, ())}
                if targets:
                    out[a] = targets
                    for t in targets:
                        if t not in pairs:
                            pairs.add(t)
                            queue.append(t)
            moves[(p, q)] = out
        names = {pair: state_name(*pair) for pair in pairs}
        if len(set(names.values())) != len(names):
            raise ValueError("state_name gives the same name to two different pairs")
        transitions = {names[pair]: {a: {names[t] for t in ts} for a, ts in out.items()}
                       for pair, out in moves.items()}
        return self._new_nfa(names.values(), sigma1 | sigma2, transitions, names[start],
                             {names[pair] for pair in pairs if is_final(*pair)})

    # -- aliases (names of the reference documentation) ------------------- #
    def successors_graph(self, state: State) -> FrozenSet[State]:
        """Alias of :meth:`successor_states` (direct successors of a state)."""
        return self.successor_states(state)

    def predecessors_graph(self, state: State) -> FrozenSet[State]:
        """Alias of :meth:`predecessor_states` (direct predecessors of a state)."""
        return self.predecessor_states(state)

    def is_included_in(self, other: Any) -> bool:
        """Alias of :meth:`language_subset`: ``L(self) ⊆ L(other)``."""
        return self.language_subset(other)

    def is_isomorphic_to(self, other: Any) -> bool:
        """Alias of :meth:`is_isomorphic`."""
        return self.is_isomorphic(other)
