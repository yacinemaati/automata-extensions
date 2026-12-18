"""
Language equations: Arden's lemma and systems of rational equations.

Items of the specification: 54 (DFA → regex through a system of equations),
57 (Arden's lemma), 58 (systems of rational equations).

Arden's lemma
-------------
If ``ε ∉ A``, the equation ``X = A·X + B`` has the unique solution
``X = A*·B``. (If ``ε ∈ A``, ``A*·B`` is still the *least* solution, which
is the one we want for automata.)

System associated with an automaton
-----------------------------------
For each state ``q``, the unknown ``X_q`` is the language accepted from
``q``::

    X_q = Σ_{q --a--> r} a·X_r  +  (ε if q is final)

The language of the automaton is ``X_initial``. The system is solved by
Gaussian elimination: each unknown is isolated with Arden's lemma and
substituted into the other equations; the solution of the initial state is
obtained last, then the others by back-substitution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Hashable, Iterable, List, Optional, Tuple

from ..regex.ast import EMPTY, EPS, EmptySet, Regex, Symbol, concat, star, union
from ..regex.parser import parse_regex
from ..utils.ordering import EPSILON, sorted_states, state_label

Var = Hashable


def arden(a: Any, b: Any) -> Regex:
    """
    Solution ``A*·B`` of the equation ``X = A·X + B`` (item 57).

    Parameters
    ----------
    a, b : Regex or str
        The coefficients (strings are parsed).

    Returns
    -------
    Regex
        ``A*·B`` (simplified).

    Complexity
    ----------
    O(|A| + |B|).

    Examples
    --------
    >>> str(arden('a', 'b'))
    'a*b'
    >>> str(arden('a|b', '()'))
    '(a|b)*'
    """
    return concat(star(parse_regex(a).simplify()), parse_regex(b).simplify()).simplify()


@dataclass
class Equation:
    """
    Right-linear equation ``X = Σ coefficients[Y]·Y + constant``.

    Attributes
    ----------
    variable : hashable
    coefficients : dict[var, Regex]
    constant : Regex
    """

    variable: Var
    coefficients: Dict[Var, Regex] = field(default_factory=dict)
    constant: Regex = EMPTY

    def copy(self) -> "Equation":
        return Equation(self.variable, dict(self.coefficients), self.constant)

    def __str__(self) -> str:
        terms = []
        for var in sorted_states(self.coefficients):
            coef = self.coefficients[var]
            if isinstance(coef, EmptySet):
                continue
            text = coef.pretty()
            if coef._prec(True) < 1:
                text = f"({text})"
            terms.append(f"{text}·{_name(var)}")
        if not isinstance(self.constant, EmptySet) or not terms:
            text = self.constant.pretty()
            if terms and self.constant._prec(True) < 1:
                text = f"({text})"
            terms.append(text)
        return f"{_name(self.variable)} = " + " + ".join(terms)


def _name(var: Var) -> str:
    return f"X{state_label(var)}"


class LinearSystem:
    """
    System of right-linear language equations (item 58).

    Examples
    --------
    >>> from automata_extensions.fa import ExtendedDFA
    >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a', 'b'},
    ...     transitions={'0': {'a': '1', 'b': '0'}, '1': {'a': '0', 'b': '1'}},
    ...     initial_state='0', final_states={'1'})
    >>> system = LinearSystem.from_automaton(d)
    >>> print(system)
    X0 = b·X0 + a·X1
    X1 = a·X0 + b·X1 + ε
    >>> str(system.solve()['0'])
    '(ab*a|b)*ab*'
    """

    def __init__(self, equations: Iterable[Equation], target: Optional[Var] = None) -> None:
        self.equations: Dict[Var, Equation] = {e.variable: e.copy() for e in equations}
        self.target = target if target is not None else next(iter(self.equations))

    @classmethod
    def from_automaton(cls, automaton: Any) -> "LinearSystem":
        """
        System ``X_q = Σ a·X_r + (ε if q final)`` of a DFA or an NFA
        (epsilon transitions give coefficients ``ε``).

        Complexity
        ----------
        O(|Q| + |E|).
        """
        equations = []
        for q in sorted_states(automaton.states):
            coefficients: Dict[Var, Regex] = {}
            for p, r, a in automaton.iter_transitions():
                if p != q:
                    continue
                term = EPS if a == EPSILON else Symbol(a)
                coefficients[r] = union(coefficients.get(r, EMPTY), term)
            constant = EPS if q in automaton.final_states else EMPTY
            equations.append(Equation(q, coefficients, constant))
        return cls(equations, target=automaton.initial_state)

    def __str__(self) -> str:
        return "\n".join(str(self.equations[v]) for v in sorted_states(self.equations))

    def solve_with_steps(self, order: Optional[List[Var]] = None
                         ) -> Tuple[Dict[Var, Regex], List[str]]:
        """
        Solve the system; return the solutions and a readable log of every
        step (Arden's lemma, substitutions, back-substitution).

        Parameters
        ----------
        order : list, optional
            Elimination order of the unknowns (default: every unknown but
            the target in sorted order, the target last). The final regular
            expression depends on this order (but not its language).

        Complexity
        ----------
        O(n³) operations on expressions for n unknowns (Gaussian
        elimination); expression sizes can grow exponentially.
        """
        eqs = {v: e.copy() for v, e in self.equations.items()}
        if order is None:
            order = [v for v in sorted_states(eqs) if v != self.target] + [self.target]
        if sorted(map(repr, order)) != sorted(map(repr, eqs)):
            raise ValueError("the order must list every unknown exactly once")
        steps = ["Initial system:", str(self)]
        solved: List[Equation] = []
        for var in order:
            eq = eqs.pop(var)
            loop = eq.coefficients.pop(var, EMPTY)
            if not isinstance(loop, EmptySet):
                s = star(loop)
                eq.coefficients = {y: concat(s, c) for y, c in eq.coefficients.items()}
                eq.constant = concat(s, eq.constant)
                steps.append(f"Arden on {_name(var)} (X = A·X + B ⇒ X = A*·B), "
                             f"A = {loop.pretty()}:  {eq}")
            for other in eqs.values():
                c = other.coefficients.pop(var, EMPTY)
                if isinstance(c, EmptySet):
                    continue
                for y, d in eq.coefficients.items():
                    other.coefficients[y] = union(other.coefficients.get(y, EMPTY), concat(c, d))
                other.constant = union(other.constant, concat(c, eq.constant))
            if eqs:
                steps.append(f"Substitution of {_name(var)}:")
                steps.append("\n".join(str(eqs[v]) for v in sorted_states(eqs)))
            solved.append(eq)

        solution: Dict[Var, Regex] = {}
        for eq in reversed(solved):  # back-substitution
            value = eq.constant
            for y, c in eq.coefficients.items():
                value = union(value, concat(c, solution[y]))
            solution[eq.variable] = value.simplify()
        steps.append(f"Solution: {_name(self.target)} = {solution[self.target].pretty()}")
        return solution, steps

    def solve(self, order: Optional[List[Var]] = None) -> Dict[Var, Regex]:
        """
        Solutions of every unknown (see :meth:`solve_with_steps`).

        Complexity
        ----------
        O(n³) operations on expressions.
        """
        return self.solve_with_steps(order)[0]
