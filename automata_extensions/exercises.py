"""
Exercise generator (§2.5 of the project: « générateur d'exercices
automatiques », « mots contre-exemples pour automates non équivalents »).

Every exercise is reproducible (``seed``) and comes with its statement and
its detailed solution, both computed with the algorithms of the library.
Statements and solutions are written in French, for the students.

    >>> from automata_extensions import ExerciseGenerator
    >>> gen = ExerciseGenerator(seed=1)
    >>> ex = gen.minimization()
    >>> ex.title
    'Minimisation'
    >>> 'Classes' in ex.solution
    True
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from .fa.dfa import ExtendedDFA
from .fa.nfa import ExtendedNFA
from .utils.ordering import sorted_states, state_label


def random_dfa(n_states: int, alphabet: Sequence[str] = "ab", seed: Optional[int] = None,
               final_ratio: float = 0.4, complete: bool = True,
               rng: Optional[random.Random] = None) -> ExtendedDFA:
    """
    Random DFA with states ``0 .. n-1`` (initial state 0). Every state is
    made accessible (a random spanning tree from 0 is drawn first), and at
    least one state is final.

    Parameters
    ----------
    n_states : int
    alphabet : sequence of str
    seed : int, optional
        For reproducible automata.
    final_ratio : float
        Probability for a state to be final.
    complete : bool
        If False, about 20 % of the transitions are removed.

    Complexity
    ----------
    O(n · |Σ|).

    Examples
    --------
    >>> d = random_dfa(4, seed=0)
    >>> len(d.states), d.is_complete(), d.accessible_states() == d.states
    (4, True, True)
    """
    rng = rng or random.Random(seed)
    alphabet = list(alphabet)
    transitions: Dict[int, Dict[str, int]] = {q: {} for q in range(n_states)}
    for q in range(1, n_states):  # spanning tree: every state is accessible
        parent = rng.randrange(q)
        free = [a for a in alphabet if a not in transitions[parent]]
        while not free:
            parent = rng.randrange(q)
            free = [a for a in alphabet if a not in transitions[parent]]
        transitions[parent][rng.choice(free)] = q
    for q in range(n_states):
        for a in alphabet:
            if a not in transitions[q] and (complete or rng.random() > 0.2):
                transitions[q][a] = rng.randrange(n_states)
    finals = {q for q in range(n_states) if rng.random() < final_ratio}
    if not finals:
        finals = {rng.randrange(n_states)}
    partial = any(a not in transitions[q] for q in transitions for a in alphabet)
    return ExtendedDFA(states=set(range(n_states)), input_symbols=set(alphabet),
                       transitions=transitions, initial_state=0, final_states=finals,
                       allow_partial=partial)


def random_regex(depth: int = 3, alphabet: Sequence[str] = "ab",
                 rng: Optional[random.Random] = None) -> str:
    """
    Random regular expression (automata-lib syntax) of bounded depth.

    Complexity
    ----------
    O(2^depth).
    """
    rng = rng or random.Random()
    if depth <= 0 or rng.random() < 0.25:
        return rng.choice(list(alphabet))
    kind = rng.choice(["union", "concat", "concat", "star"])
    if kind == "star":
        inner = random_regex(depth - 1, alphabet, rng)
        return f"({inner})*" if len(inner) > 1 else f"{inner}*"
    left = random_regex(depth - 1, alphabet, rng)
    right = random_regex(depth - 1, alphabet, rng)
    if kind == "union" and left != right:
        return f"({left}|{right})"
    return left + right


def describe(automaton: Any) -> str:
    """
    Transition table of an automaton as text (``→`` initial, ``*`` final).

    Examples
    --------
    >>> d = ExtendedDFA(states={0, 1}, input_symbols={'a'},
    ...     transitions={0: {'a': 1}, 1: {'a': 0}}, initial_state=0, final_states={1})
    >>> print(describe(d))
         | a
    -----+---
    →  0 | 1
    *  1 | 0
    """
    symbols = sorted(automaton.input_symbols)
    delta = automaton._delta()
    if any("" in m for m in delta.values()):
        symbols.append("")
    rows = []
    for q in sorted_states(automaton.states):
        mark = ("→" if q == automaton.initial_state else "") + \
               ("*" if q in automaton.final_states else "")
        cells = []
        for a in symbols:
            targets = sorted_states(delta.get(q, {}).get(a, ()))
            if not targets:
                cells.append("-")
            elif automaton._is_dfa():
                cells.append(state_label(targets[0]))
            else:
                cells.append("{" + ",".join(map(state_label, targets)) + "}")
        rows.append((mark, state_label(q), cells))
    w0 = max(len(r[1]) for r in rows) + 3
    widths = [max([len(a or "ε")] + [len(r[2][i]) for r in rows]) for i, a in enumerate(symbols)]
    lines = [" " * w0 + " | " + " | ".join((a or "ε").ljust(w) for a, w in zip(symbols, widths)),
             "-" * (w0 + 1) + "+" + "+".join("-" * (w + 2) for w in widths)]
    for mark, name, cells in rows:
        lines.append(f"{mark:<2}{name:>{w0 - 2}} | "
                     + " | ".join(c.ljust(w) for c, w in zip(cells, widths)))
    return "\n".join(line.rstrip() for line in lines)


@dataclass
class Exercise:
    """An exercise: title, statement, solution and the underlying objects."""

    title: str
    statement: str
    solution: str
    data: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"=== {self.title} ===\n\n{self.statement}"

    def with_solution(self) -> str:
        """Statement followed by the solution."""
        return f"{self}\n\n--- Corrigé ---\n\n{self.solution}"

    def to_markdown(self) -> str:
        """Markdown version (statement and solution in code blocks)."""
        return (f"## {self.title}\n\n```\n{self.statement}\n```\n\n"
                f"<details><summary>Corrigé</summary>\n\n```\n{self.solution}\n```\n"
                f"</details>\n")


class ExerciseGenerator:
    """
    Reproducible generator of automata exercises with their solutions.

    Parameters
    ----------
    seed : int, optional
    alphabet : str
        Alphabet of the automata and expressions (default ``'ab'``).

    Examples
    --------
    >>> gen = ExerciseGenerator(seed=3)
    >>> [ex.title for ex in gen.sheet()]  # doctest: +NORMALIZE_WHITESPACE
    ['Reconnaissance de mots', 'Déterminisation', 'Minimisation',
     'Expression → automate', 'Automate → expression', 'Équivalence', 'Complémentaire']
    """

    def __init__(self, seed: Optional[int] = None, alphabet: str = "ab") -> None:
        self.rng = random.Random(seed)
        self.alphabet = alphabet

    def _words(self, k: int, max_length: int = 6) -> List[str]:
        words = set()
        while len(words) < k:
            n = self.rng.randint(0, max_length)
            words.add("".join(self.rng.choice(self.alphabet) for _ in range(n)))
        return sorted(words, key=lambda w: (len(w), w))

    def membership(self, n_states: int = 4) -> Exercise:
        """Which of these words are accepted? (solution: the runs)."""
        d = random_dfa(n_states, self.alphabet, rng=self.rng)
        words = self._words(5)
        statement = (f"Soit l'automate déterministe suivant :\n\n{describe(d)}\n\n"
                     "Pour chacun des mots suivants, dire s'il est accepté, en donnant "
                     "l'exécution :\n" + "\n".join(f"  - {w or 'ε'}" for w in words))
        solution = "\n".join(f"{w or 'ε'} : {d.run(w)}" for w in words)
        return Exercise("Reconnaissance de mots", statement, solution,
                        {"automaton": d, "words": words})

    def determinization(self, n_states: int = 3) -> Exercise:
        """Determinise a small NFA (solution: the subset table)."""
        transitions: Dict[int, Dict[str, set]] = {q: {} for q in range(n_states)}
        for q in range(n_states):
            for a in self.alphabet:
                targets = {r for r in range(n_states) if self.rng.random() < 0.4}
                if targets:
                    transitions[q][a] = targets
        finals = {self.rng.randrange(n_states)}
        n = ExtendedNFA(states=set(range(n_states)), input_symbols=set(self.alphabet),
                        transitions=transitions, initial_state=0, final_states=finals)
        d = n.determinize()
        statement = (f"Déterminiser l'automate non déterministe suivant par la "
                     f"construction des sous-ensembles :\n\n{describe(n)}")
        solution = (f"Automate des sous-ensembles accessibles ({len(d.states)} états) :\n\n"
                    f"{describe(d)}")
        return Exercise("Déterminisation", statement, solution, {"nfa": n, "dfa": d})

    def minimization(self, n_states: int = 4) -> Exercise:
        """
        Minimise a DFA that has redundant states (a minimal DFA in which
        some states were duplicated).
        """
        base = random_dfa(n_states, self.alphabet, rng=self.rng).minimize().rename_states()
        states = sorted_states(base.states)
        copies = {q: f"{state_label(q)}'" for q in self.rng.sample(states, min(2, len(states)))}
        transitions = {}
        for q in states:
            transitions[q] = {}
            for a, r in base.transitions[q].items():
                # half of the arrows towards a duplicated state go to its copy
                transitions[q][a] = copies[r] if r in copies and self.rng.random() < 0.5 else r
        for q, c in copies.items():
            transitions[c] = dict(base.transitions[q])
        d = ExtendedDFA(states=set(transitions), input_symbols=base.input_symbols,
                        transitions=transitions, initial_state=base.initial_state,
                        final_states=set(base.final_states) | {copies[q] for q in copies
                                                               if q in base.final_states},
                        allow_partial=not base.is_complete())
        m = d.minimize()
        classes = d.equivalence_classes()
        statement = (f"Minimiser l'automate suivant (table des paires distinguables, "
                     f"puis classes d'équivalence) :\n\n{describe(d)}")
        solution = (f"Table des paires (numéro de l'étape où la paire est séparée) :\n"
                    f"{d.pair_table()}\n\nClasses : "
                    + ", ".join("{" + ",".join(map(state_label, sorted_states(c))) + "}"
                                for c in classes)
                    + f"\n\nAutomate minimal ({len(m.states)} états) :\n\n"
                    f"{describe(m.rename_states())}")
        return Exercise("Minimisation", statement, solution, {"automaton": d, "minimal": m})

    def regex_to_automaton(self, depth: int = 3) -> Exercise:
        """Build an automaton for a random regular expression."""
        regex = random_regex(depth, self.alphabet, self.rng)
        d = ExtendedDFA.from_regex(regex, input_symbols=set(self.alphabet))
        statement = (f"Construire un automate fini déterministe reconnaissant le langage "
                     f"de l'expression régulière  {regex}")
        solution = (f"Automate minimal ({len(d.states)} états) :\n\n{describe(d)}\n\n"
                    f"Mots courts du langage : {', '.join(w or 'ε' for w in d.words(4)[:10])}")
        return Exercise("Expression → automate", statement, solution,
                        {"regex": regex, "dfa": d})

    def automaton_to_regex(self, n_states: int = 3) -> Exercise:
        """Find a regular expression of a small automaton (Arden)."""
        d = random_dfa(n_states, self.alphabet, rng=self.rng).minimize().rename_states()
        regex, steps = d.equations().solve_with_steps()
        statement = (f"Donner une expression régulière du langage de l'automate suivant "
                     f"(méthode d'Arden ou élimination d'états) :\n\n{describe(d)}")
        solution = "\n".join(steps) + f"\n\nExpression : {d.best_regex()}"
        return Exercise("Automate → expression", statement, solution,
                        {"automaton": d, "regex": regex[d.initial_state]})

    def equivalence(self, n_states: int = 3) -> Exercise:
        """
        Are these two automata equivalent? Half of the time they are (the
        second one is a disguised version of the first); otherwise the
        solution gives a shortest counterexample word.
        """
        a = random_dfa(n_states, self.alphabet, rng=self.rng)
        if self.rng.random() < 0.5:
            b = a.minimize().rename_states(prefix="p")
        else:
            b = random_dfa(n_states, self.alphabet, rng=self.rng).rename_states(prefix="p")
        word = a.distinguishing_word(b)
        statement = (f"Les deux automates suivants reconnaissent-ils le même langage ?\n\n"
                     f"A :\n{describe(a)}\n\nB :\n{describe(b)}")
        if word is None:
            solution = "Oui : les deux automates sont équivalents (même automate minimal)."
        else:
            who = "A" if a.accepts(word) else "B"
            solution = (f"Non : le mot « {word or 'ε'} » est accepté par {who} seulement.\n"
                        f"A : {a.run(word)}\nB : {b.run(word)}")
        return Exercise("Équivalence", statement, solution,
                        {"a": a, "b": b, "counterexample": word})

    def complement(self, n_states: int = 3) -> Exercise:
        """Complement a (possibly partial) DFA: complete it first."""
        d = random_dfa(n_states, self.alphabet, rng=self.rng, complete=False)
        c = d.complement()
        statement = (f"Construire un automate du complémentaire du langage de :\n\n"
                     f"{describe(d)}\n\n(Attention : l'automate n'est peut-être pas complet.)")
        solution = (("Compléter avec un état puits ⊥, puis " if not d.is_complete() else "")
                    + f"échanger états finaux et non finaux :\n\n{describe(c)}")
        return Exercise("Complémentaire", statement, solution, {"automaton": d, "complement": c})

    def sheet(self) -> List[Exercise]:
        """One exercise of each kind."""
        return [self.membership(), self.determinization(), self.minimization(),
                self.regex_to_automaton(), self.automaton_to_regex(),
                self.equivalence(), self.complement()]
