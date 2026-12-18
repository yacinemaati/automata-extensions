"""
Execution traces of push-down automata.

A configuration is a triple (state, remaining input, stack). The trace of
an accepted word is the sequence of configurations of one accepting run;
the stack is written **top first** (``AA#`` means ``A`` on top of ``A`` on
top of ``#``).
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional, Tuple

from automata.pda.configuration import PDAConfiguration
from automata.pda.dpda import DPDA
from automata.pda.npda import NPDA
from automata.pda.stack import PDAStack

Config = Tuple[Any, str, str]  # (state, remaining input, stack top first)


def _show(config: Any) -> Config:
    stack = "".join(reversed(tuple(config.stack))) or "ε"
    return (config.state, config.remaining_input or "ε", stack)


def format_trace(trace: List[Config]) -> str:
    """Table ``step | state | remaining input | stack``."""
    lines = ["step | state | input       | stack (top first)",
             "-----+-------+-------------+------------------"]
    for i, (state, remaining, stack) in enumerate(trace):
        lines.append(f"{i:>4} | {str(state):<5} | {remaining:<11} | {stack}")
    return "\n".join(lines)


class PDATraceMixin:
    """Traces of push-down automata (works for DPDA and NPDA)."""

    __slots__ = ()

    @property
    def input_parameters(self) -> Dict[str, Any]:
        """Constructor parameters, collected along the MRO (see CoreMixin)."""
        names: List[str] = []
        for klass in type(self).__mro__:
            for name in getattr(klass, "__slots__", ()):
                if not name.startswith("_") and name not in names:
                    names.append(name)
        return {name: getattr(self, name) for name in names}

    def trace(self, word: str, max_configurations: int = 50_000,
              max_stack: Optional[int] = None) -> Optional[List[Config]]:
        """
        One accepting run of ``word`` as a list of configurations
        ``(state, remaining input, stack)``, or None if the word is rejected.

        For an NPDA, the configurations are explored breadth first (the
        first accepting run found is one of the shortest). Because an NPDA
        may push forever with ε-moves, the search is bounded: at most
        ``max_configurations`` configurations and stacks of at most
        ``max_stack`` symbols (default ``2·|w| + 5``).

        Complexity
        ----------
        O(max_configurations) in the worst case.

        Examples
        --------
        >>> from automata_extensions.grammar import Grammar
        >>> pda = Grammar.from_string("S -> aSb | ε").to_pda()
        >>> print(format_trace(pda.trace("ab")))
        step | state | input       | stack (top first)
        -----+-------+-------------+------------------
           0 | q     | ab          | S
           1 | q     | ab          | aSb
           2 | q     | b           | Sb
           3 | q     | b           | b
           4 | q     | ε           | ε
        """
        if isinstance(self, DPDA):
            try:
                steps = list(self.read_input_stepwise(word))
            except Exception:
                return None
            return [_show(c) for c in steps]
        if max_stack is None:
            max_stack = 2 * len(word) + 5
        start = PDAConfiguration(self.initial_state, word,
                                 PDAStack([self.initial_stack_symbol]))
        parent: Dict[Any, Any] = {start: None}
        queue = deque([start])
        while queue and len(parent) < max_configurations:
            config = queue.popleft()
            if self._has_accepted(config):
                path = []
                while config is not None:
                    path.append(_show(config))
                    config = parent[config]
                return path[::-1]
            for new in self._get_next_configurations(config):
                if len(new.stack) <= max_stack and new not in parent:
                    parent[new] = config
                    queue.append(new)
        return None

    def accepts(self, word: str, **kwargs: Any) -> bool:
        """
        Membership test by the bounded search of :meth:`trace` (unlike
        automata-lib's ``accepts_input``, it always terminates).
        """
        return self.trace(word, **kwargs) is not None

    def trace_table(self, word: str) -> str:
        """The trace of :meth:`trace` as a text table."""
        trace = self.trace(word)
        return "rejected" if trace is None else format_trace(trace)


class ExtendedNPDA(PDATraceMixin, NPDA):
    """automata-lib's NPDA + traces."""

    __slots__ = ()


class ExtendedDPDA(PDATraceMixin, DPDA):
    """automata-lib's DPDA + traces."""

    __slots__ = ()
