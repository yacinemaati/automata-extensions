"""
Shared fixtures.

The two fixtures of the reference documentation (``d`` and ``n``) are
reused, plus the edge cases required by the project: empty language,
single state, inaccessible states, sink state, several components.
"""

import itertools
import random

import pytest

from automata_extensions.exercises import random_dfa
from automata_extensions.fa import ExtendedDFA, ExtendedNFA


@pytest.fixture
def d():
    """Words over {a, b} whose number of a is a multiple of 3."""
    return ExtendedDFA(
        states={"0", "1", "2"}, input_symbols={"a", "b"},
        transitions={"0": {"a": "1", "b": "0"},
                     "1": {"a": "2", "b": "1"},
                     "2": {"a": "0", "b": "2"}},
        initial_state="0", final_states={"0"})


@pytest.fixture
def n():
    """NFA with an epsilon transition: a*a b* | a* (from p)."""
    return ExtendedNFA(
        states={"p", "q", "r"}, input_symbols={"a", "b"},
        transitions={"p": {"a": {"p", "q"}, "": {"r"}},
                     "q": {"b": {"q"}},
                     "r": {"a": {"r"}}},
        initial_state="p", final_states={"q", "r"})


@pytest.fixture
def empty_dfa():
    """Empty language: no final state."""
    return ExtendedDFA(states={0, 1}, input_symbols={"a", "b"},
                       transitions={0: {"a": 1, "b": 0}, 1: {"a": 1, "b": 1}},
                       initial_state=0, final_states=set())


@pytest.fixture
def single_state():
    """One state, initial and final, loops on every letter: Σ*."""
    return ExtendedDFA(states={"s"}, input_symbols={"a", "b"},
                       transitions={"s": {"a": "s", "b": "s"}},
                       initial_state="s", final_states={"s"})


@pytest.fixture
def with_inaccessible():
    """States 3 and 4 cannot be reached from 0."""
    return ExtendedDFA(states={0, 1, 2, 3, 4}, input_symbols={"a", "b"},
                       transitions={0: {"a": 1, "b": 0}, 1: {"a": 2, "b": 0},
                                    2: {"a": 2, "b": 2}, 3: {"a": 4, "b": 0},
                                    4: {"a": 3, "b": 4}},
                       initial_state=0, final_states={2, 4})


@pytest.fixture
def with_sink():
    """'ab' only, with an explicit sink state 'x'."""
    return ExtendedDFA(states={"i", "a", "ab", "x"}, input_symbols={"a", "b"},
                       transitions={"i": {"a": "a", "b": "x"}, "a": {"a": "x", "b": "ab"},
                                    "ab": {"a": "x", "b": "x"}, "x": {"a": "x", "b": "x"}},
                       initial_state="i", final_states={"ab"})


@pytest.fixture
def two_components():
    """Two cycles {0,1} and {2,3} linked by 1 -b-> 2."""
    return ExtendedDFA(states={0, 1, 2, 3}, input_symbols={"a", "b"},
                       transitions={0: {"a": 1}, 1: {"a": 0, "b": 2},
                                    2: {"a": 3}, 3: {"a": 2}},
                       initial_state=0, final_states={3}, allow_partial=True)


@pytest.fixture
def partial_dfa():
    """Partial DFA for a b* (missing transitions)."""
    return ExtendedDFA(states={0, 1}, input_symbols={"a", "b"},
                       transitions={0: {"a": 1}, 1: {"b": 1}},
                       initial_state=0, final_states={1}, allow_partial=True)


def all_words(alphabet="ab", max_length=5):
    """Every word of length <= max_length (oracle for language tests)."""
    for k in range(max_length + 1):
        for letters in itertools.product(sorted(alphabet), repeat=k):
            yield "".join(letters)


def same_language(a, b, alphabet="ab", max_length=6):
    """Brute-force comparison on every short word (independent oracle)."""
    return all(a.accepts(w) == b.accepts(w) for w in all_words(alphabet, max_length))


def random_dfas(count=25, seed=2024, max_states=5, complete=True):
    """Reproducible random DFAs for property-based tests."""
    rng = random.Random(seed)
    return [random_dfa(rng.randint(1, max_states), "ab", rng=rng, complete=complete)
            for _ in range(count)]


def random_nfa(rng, n_states=4, epsilon=True):
    """Random NFA, possibly with epsilon transitions."""
    symbols = ["a", "b"] + ([""] if epsilon else [])
    transitions = {q: {} for q in range(n_states)}
    for q in range(n_states):
        for a in symbols:
            targets = {r for r in range(n_states) if rng.random() < (0.2 if a == "" else 0.35)}
            if targets:
                transitions[q][a] = targets
    finals = {q for q in range(n_states) if rng.random() < 0.4} or {n_states - 1}
    return ExtendedNFA(states=set(range(n_states)), input_symbols={"a", "b"},
                       transitions=transitions, initial_state=0, final_states=finals)


def random_nfas(count=25, seed=7, epsilon=True):
    rng = random.Random(seed)
    return [random_nfa(rng, rng.randint(1, 4), epsilon) for _ in range(count)]
