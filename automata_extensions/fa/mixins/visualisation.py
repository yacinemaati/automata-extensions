"""
VisualisationMixin: DOT, SVG, PNG, PDF, TikZ and LaTeX exports.

Items of the specification: 40 (DOT export) and 41 (SVG/PDF/TikZ export).

* ``dot()`` and ``tikz()`` / ``latex()`` are generated in **pure Python**
  (no external program needed, as asked in §2.3: « sans dépendre
  uniquement de Graphviz »);
* ``svg()``, ``png()``, ``pdf()`` call the ``dot`` program of Graphviz
  through the ``graphviz`` Python package (all of them are built on
  ``dot()``, so there is no duplicated code);
* in Jupyter, an automaton is displayed automatically as an SVG drawing
  (this replaces automata-lib's display, which needs ``pygraphviz``).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict, Hashable, Iterable, List, Optional, Set, Tuple, Union

from ...utils.ordering import EPSILON, sorted_states, state_label

State = Hashable
PathLike = Union[str, os.PathLike]

_WINDOWS_GRAPHVIZ = [
    r"C:\Program Files\Graphviz\bin",
    r"C:\Program Files (x86)\Graphviz\bin",
]


def ensure_graphviz() -> None:
    """
    Make the Graphviz ``dot`` program reachable (adds the usual Windows
    installation folder to ``PATH`` if needed).

    Raises
    ------
    RuntimeError
        If ``dot`` cannot be found.
    """
    if shutil.which("dot"):
        return
    for folder in _WINDOWS_GRAPHVIZ:
        if os.path.exists(os.path.join(folder, "dot.exe")):
            os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
            return
    raise RuntimeError(
        "Graphviz's 'dot' program was not found. Install Graphviz "
        "(Windows: winget install Graphviz.Graphviz) and add it to PATH."
    )


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


class VisualisationMixin:
    """Exports of the automaton drawing."""

    __slots__ = ()

    def _edge_labels(self) -> Dict[Tuple[State, State], List[str]]:
        """Transitions grouped by (source, target), labels sorted."""
        labels: Dict[Tuple[State, State], Set[str]] = {}
        for p, q, a in self.iter_transitions():
            text = "ε" if a == EPSILON else str(a)
            labels.setdefault((p, q), set()).add(text)
        return {k: sorted(v) for k, v in labels.items()}

    def _node_ids(self) -> Dict[State, str]:
        return {q: f"s{i}" for i, q in enumerate(sorted_states(self.states))}

    def dot(self, highlight_states: Iterable[State] = (),
            highlight_edges: Iterable[Tuple[State, State]] = (),
            rankdir: str = "LR") -> str:
        """
        Graphviz DOT description of the automaton (item 40), generated
        without any external program.

        Parameters
        ----------
        highlight_states : iterable of states, optional
            States drawn in colour (used by the animation).
        highlight_edges : iterable of (source, target), optional
            Arcs drawn in colour.
        rankdir : str, default 'LR'
            Layout direction ('LR' left to right, 'TB' top to bottom).

        Returns
        -------
        str
            The DOT source.

        Complexity
        ----------
        O(|Q| + |E|).

        Examples
        --------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> d = ExtendedDFA(states={'0', '1'}, input_symbols={'a'},
        ...     transitions={'0': {'a': '1'}, '1': {'a': '1'}},
        ...     initial_state='0', final_states={'1'})
        >>> print(d.dot())
        digraph automaton {
          rankdir=LR;
          node [fontname="Helvetica"];
          edge [fontname="Helvetica"];
          __start [shape=point, style=invis];
          s0 [label="0", shape=circle];
          s1 [label="1", shape=doublecircle];
          __start -> s0;
          s0 -> s1 [label="a"];
          s1 -> s1 [label="a"];
        }
        """
        ids = self._node_ids()
        hs, he = set(highlight_states), set(highlight_edges)
        finals = set(self.final_states)
        lines = [
            "digraph automaton {",
            f"  rankdir={rankdir};",
            '  node [fontname="Helvetica"];',
            '  edge [fontname="Helvetica"];',
            "  __start [shape=point, style=invis];",
        ]
        for q in sorted_states(self.states):
            shape = "doublecircle" if q in finals else "circle"
            style = ', style=filled, fillcolor="#ffd54f"' if q in hs else ""
            lines.append(f'  {ids[q]} [label="{_escape(state_label(q))}", shape={shape}{style}];')
        lines.append(f"  __start -> {ids[self.initial_state]};")
        for (p, q), labels in sorted(self._edge_labels().items(),
                                     key=lambda e: (ids[e[0][0]], ids[e[0][1]])):
            style = ', color="#e65100", penwidth=2.5' if (p, q) in he else ""
            lines.append(f'  {ids[p]} -> {ids[q]} [label="{_escape(",".join(labels))}"{style}];')
        lines.append("}")
        return "\n".join(lines)

    def graph(self, **kwargs: Any) -> Any:
        """
        ``graphviz.Source`` object (displayed as a drawing in Jupyter).
        Keyword arguments are passed to :meth:`dot`.
        """
        import graphviz

        ensure_graphviz()
        return graphviz.Source(self.dot(**kwargs))

    def _render(self, fmt: str, path: Optional[PathLike], **kwargs: Any) -> bytes:
        data = self.graph(**kwargs).pipe(format=fmt)
        if path is not None:
            Path(path).write_bytes(data)
        return data

    def svg(self, path: Optional[PathLike] = None, **kwargs: Any) -> str:
        """
        SVG drawing (item 41), computed by Graphviz; written to ``path`` if
        given.

        Returns
        -------
        str
            The SVG document.

        Complexity
        ----------
        That of the Graphviz layout (fast for teaching-size automata).
        """
        return self._render("svg", path, **kwargs).decode("utf-8")

    def png(self, path: Optional[PathLike] = None, **kwargs: Any) -> bytes:
        """PNG image (bytes), written to ``path`` if given."""
        return self._render("png", path, **kwargs)

    def pdf(self, path: Optional[PathLike] = None, **kwargs: Any) -> bytes:
        """PDF document (bytes), written to ``path`` if given (item 41)."""
        return self._render("pdf", path, **kwargs)

    def display(self, **kwargs: Any) -> Any:
        """Show the automaton in a Jupyter notebook (returns the graph)."""
        try:
            from IPython.display import SVG, display
        except ImportError:  # pragma: no cover - outside Jupyter
            return self.graph(**kwargs)
        display(SVG(self.svg(**kwargs)))
        return None

    def _repr_mimebundle_(self, include: Any = None, exclude: Any = None) -> Dict[str, str]:
        """Automatic display in Jupyter (SVG, or the DOT text as fallback)."""
        try:
            return {"image/svg+xml": self.svg(), "text/plain": repr(self)}
        except Exception:  # Graphviz missing: show something useful anyway
            return {"text/plain": self.dot()}

    # ------------------------------------------------------------------ #
    # TikZ / LaTeX (pure Python layout)
    # ------------------------------------------------------------------ #
    def _layout(self, distance: float) -> Dict[State, Tuple[float, float]]:
        """
        Layered layout: x = BFS distance from the initial state, states of
        the same layer stacked vertically (unreachable states last).
        """
        levels = self.bfs_levels()
        last = max(levels.values(), default=0) + 1
        for q in sorted_states(self.states):
            levels.setdefault(q, last)
        layers: Dict[int, List[State]] = {}
        for q in sorted_states(self.states):
            layers.setdefault(levels[q], []).append(q)
        position = {}
        for level, members in layers.items():
            for i, q in enumerate(members):
                y = (len(members) - 1) / 2 - i
                position[q] = (round(level * distance, 2), round(y * distance, 2))
        return position

    def tikz(self, distance: float = 2.5) -> str:
        """
        TikZ code of the automaton (``tikzpicture`` environment, library
        ``automata``), with a pure Python layout (item 41).

        Parameters
        ----------
        distance : float, default 2.5
            Distance in cm between two layers.

        Returns
        -------
        str
            To be included in a LaTeX document that loads
            ``\\usetikzlibrary{automata, arrows.meta}``.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        ids = self._node_ids()
        position = self._layout(distance)
        finals = set(self.final_states)
        lines = [
            r"\begin{tikzpicture}[>={Stealth[round]}, shorten >=1pt, auto,"
            r" node distance=2.5cm, semithick]"
        ]
        for q in sorted_states(self.states):
            options = ["state"]
            if q == self.initial_state:
                options.append("initial")
            if q in finals:
                options.append("accepting")
            x, y = position[q]
            label = _latex_label(state_label(q))
            lines.append(f"  \\node[{', '.join(options)}] ({ids[q]}) at ({x},{y}) {{${label}$}};")
        labels = self._edge_labels()
        lines.append(r"  \path[->]")
        for (p, q), texts in sorted(labels.items(), key=lambda e: (ids[e[0][0]], ids[e[0][1]])):
            text = ",".join("\\varepsilon" if t == "ε" else _latex_label(t) for t in texts)
            if p == q:
                bend = "loop above"
            elif (q, p) in labels:
                bend = "bend left"
            else:
                bend = ""
            lines.append(f"    ({ids[p]}) edge [{bend}] node {{${text}$}} ({ids[q]})")
        lines.append("  ;")
        lines.append(r"\end{tikzpicture}")
        return "\n".join(lines)

    def latex(self, distance: float = 2.5) -> str:
        """
        Complete, compilable LaTeX document (class ``standalone``)
        containing the TikZ drawing.

        Complexity
        ----------
        O(|Q| + |E|).
        """
        return "\n".join([
            r"\documentclass[tikz, border=5pt]{standalone}",
            r"\usetikzlibrary{automata, arrows.meta, positioning}",
            r"\begin{document}",
            self.tikz(distance),
            r"\end{document}",
        ])


def _latex_label(text: str) -> str:
    """Escape a state or symbol name for LaTeX math mode."""
    replacements = {"{": r"\{", "}": r"\}", "∅": r"\emptyset", "⊥": r"\bot",
                    "_": r"\_", "#": r"\#", "ε": r"\varepsilon"}
    text = "".join(replacements.get(c, c) for c in text)
    # q12 -> q_{12} for a nicer rendering
    head = text.rstrip("0123456789")
    if head and head != text and head.isalpha():
        return f"{head}_{{{text[len(head):]}}}"
    return text

