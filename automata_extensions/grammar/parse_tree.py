"""
Derivation trees (parse trees) — item 56.

A tree is made of :class:`Node` (a non-terminal and its children, in the
order of the production used) and :class:`Leaf` (a terminal, or ``ε`` for
an empty production). Reading the leaves from left to right gives the
derived word; expanding the nodes from left to right (resp. right to left)
gives the leftmost (resp. rightmost) derivation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple, Union

EPS_LABEL = "ε"


@dataclass(frozen=True)
class Leaf:
    """A leaf: a terminal symbol (or ``ε``)."""

    symbol: str

    def word(self) -> str:
        """The word of the leaf (empty for ``ε``)."""
        return "" if self.symbol == EPS_LABEL else self.symbol

    def __str__(self) -> str:
        return self.symbol


@dataclass(frozen=True)
class Node:
    """An internal node: a non-terminal and its children."""

    symbol: str
    children: Tuple[Union["Node", Leaf], ...]

    def word(self) -> str:
        """Concatenation of the leaves (the derived word)."""
        return "".join(child.word() for child in self.children)

    def __str__(self) -> str:
        return f"{self.symbol}(" + " ".join(map(str, self.children)) + ")"


Tree = Union[Node, Leaf]


def _render_form(form: Tuple[str, ...]) -> str:
    if not form:
        return EPS_LABEL
    spaced = any(len(s) > 1 for s in form)
    return (" " if spaced else "").join(form)


class ParseTree:
    """
    A derivation tree with display and derivation methods.

    Examples
    --------
    >>> from automata_extensions.grammar import Grammar
    >>> g = Grammar.from_string("S -> aSb | ε")
    >>> tree = g.parse("aabb")
    >>> tree.word()
    'aabb'
    >>> print(tree.leftmost_derivation_string())
    S ⇒ aSb ⇒ aaSbb ⇒ aabb
    >>> print(tree.draw())
    S
    ├── a
    ├── S
    │   ├── a
    │   ├── S
    │   │   └── ε
    │   └── b
    └── b
    """

    def __init__(self, root: Node) -> None:
        self.root = root

    def word(self) -> str:
        """The derived word (yield of the tree)."""
        return self.root.word()

    def __str__(self) -> str:
        return str(self.root)

    def __repr__(self) -> str:
        return f"ParseTree({self.root})"

    def depth(self) -> int:
        """Height of the tree (a leaf has depth 0)."""
        def height(t: Tree) -> int:
            return 0 if isinstance(t, Leaf) else 1 + max(height(c) for c in t.children)
        return height(self.root)

    def draw(self) -> str:
        """ASCII drawing of the tree."""
        def lines(t: Tree) -> List[str]:
            if isinstance(t, Leaf):
                return [t.symbol]
            out = [t.symbol]
            for i, child in enumerate(t.children):
                last = i == len(t.children) - 1
                sub = lines(child)
                out.append(("└── " if last else "├── ") + sub[0])
                out.extend(("    " if last else "│   ") + s for s in sub[1:])
            return out
        return "\n".join(lines(self.root))

    def _derivation(self, leftmost: bool) -> List[Tuple[str, ...]]:
        frontier: List[Tree] = [self.root]
        forms = [tuple(n.symbol for n in frontier)]
        while True:
            indices = [i for i, t in enumerate(frontier) if isinstance(t, Node)]
            if not indices:
                break
            i = indices[0] if leftmost else indices[-1]
            children = [c for c in frontier[i].children
                        if not (isinstance(c, Leaf) and c.symbol == EPS_LABEL)]
            frontier = frontier[:i] + children + frontier[i + 1:]
            forms.append(tuple(t.symbol for t in frontier))
        return forms

    def leftmost_derivation(self) -> List[Tuple[str, ...]]:
        """Sentential forms of the leftmost derivation (tuples of symbols)."""
        return self._derivation(leftmost=True)

    def rightmost_derivation(self) -> List[Tuple[str, ...]]:
        """Sentential forms of the rightmost derivation."""
        return self._derivation(leftmost=False)

    def leftmost_derivation_string(self) -> str:
        """``S ⇒ aSb ⇒ ...`` for the leftmost derivation."""
        return " ⇒ ".join(_render_form(f) for f in self.leftmost_derivation())

    def rightmost_derivation_string(self) -> str:
        """``S ⇒ ...`` for the rightmost derivation."""
        return " ⇒ ".join(_render_form(f) for f in self.rightmost_derivation())

    def sequence(self, arrow: str = "=>") -> str:
        """
        Compact leftmost derivation, symbols glued together
        (``0 => a1 => aa2 => aaa``), as in the reference documentation.
        """
        forms = ["".join(f) or EPS_LABEL for f in self.leftmost_derivation()]
        return f" {arrow} ".join(forms)

    def to_dot(self) -> str:
        """
        Graphviz DOT description of the tree (internal nodes as ellipses,
        leaves as plain text).
        """
        lines = ["digraph tree {", '  node [fontname="Helvetica"];', "  ordering=out;"]
        counter = [0]

        def visit(t: Tree) -> str:
            name = f"n{counter[0]}"
            counter[0] += 1
            label = t.symbol.replace('"', '\\"')
            if isinstance(t, Leaf):
                lines.append(f'  {name} [label="{label}", shape=plaintext];')
            else:
                lines.append(f'  {name} [label="{label}", shape=ellipse];')
                for child in t.children:
                    lines.append(f"  {name} -> {visit(child)};")
            return name

        visit(self.root)
        lines.append("}")
        return "\n".join(lines)

    def to_svg(self) -> str:
        """SVG drawing of the tree (requires Graphviz)."""
        import graphviz

        from ..fa.mixins.visualisation import ensure_graphviz

        ensure_graphviz()
        return graphviz.Source(self.to_dot()).pipe(format="svg").decode("utf-8")

    def _repr_svg_(self) -> str:  # automatic display in Jupyter
        try:
            return self.to_svg()
        except Exception:  # pragma: no cover - Graphviz missing
            return f"<pre>{self.draw()}</pre>"
