"""Generate the diagrams used in README.md and in the PDF documentation.

Usage (from the root of the repository):  python examples/generate_images.py
"""

from pathlib import Path

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import Grammar

OUT = Path(__file__).resolve().parent.parent / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

d = ExtendedDFA(states={"0", "1", "2"}, input_symbols={"a", "b"},
                transitions={"0": {"a": "1", "b": "0"}, "1": {"a": "2", "b": "1"},
                             "2": {"a": "0", "b": "2"}},
                initial_state="0", final_states={"0"})
n = ExtendedNFA(states={"p", "q", "r"}, input_symbols={"a", "b"},
                transitions={"p": {"a": {"p", "q"}, "": {"r"}}, "q": {"b": {"q"}},
                             "r": {"a": {"r"}}},
                initial_state="p", final_states={"q", "r"})
with_sink = ExtendedDFA(states={"i", "a", "ab", "x", "z"}, input_symbols={"a", "b"},
                        transitions={"i": {"a": "a", "b": "x"}, "a": {"a": "x", "b": "ab"},
                                     "ab": {"a": "x", "b": "x"}, "x": {"a": "x", "b": "x"},
                                     "z": {"a": "i", "b": "z"}},
                        initial_state="i", final_states={"ab"})

d.svg(OUT / "d.svg")
n.svg(OUT / "n.svg")
n.determinize().rename_states().svg(OUT / "n_determinized.svg")
with_sink.svg(OUT / "with_sink.svg")
with_sink.trim().svg(OUT / "with_sink_trim.svg")
ExtendedDFA.from_regex("(a|b)*abb").svg(OUT / "abb_minimal.svg")
path = d.trace("aab")
d.svg(OUT / "d_highlight.svg", highlight_states={"2"},
      highlight_edges={(p, q) for p, _, q in path})
Path(OUT / "parse_tree.svg").write_text(
    Grammar.from_string("E -> E+T | T\nT -> T*F | F\nF -> (E) | a").parse("a+a*a").to_svg(),
    encoding="utf-8")
d.animate("abaab", Path(__file__).resolve().parent / "animation_d.html")
print("images written to", OUT)
