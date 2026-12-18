"""Create (and execute) the demonstration notebooks of the notebooks/ folder.

Usage (from the root of the repository):  python examples/make_notebooks.py
"""

from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

OUT = Path(__file__).resolve().parent.parent / "notebooks"
OUT.mkdir(exist_ok=True)

FIXTURES = '''from automata_extensions.fa import ExtendedDFA, ExtendedNFA

d = ExtendedDFA(
    states={"0", "1", "2"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"},
                 "1": {"a": "2", "b": "1"},
                 "2": {"a": "0", "b": "2"}},
    initial_state="0", final_states={"0"},
)
n = ExtendedNFA(
    states={"p", "q", "r"}, input_symbols={"a", "b"},
    transitions={"p": {"a": {"p", "q"}, "": {"r"}},
                 "q": {"b": {"q"}},
                 "r": {"a": {"r"}}},
    initial_state="p", final_states={"q", "r"},
)'''

NOTEBOOKS = {
    "01_automates_finis.ipynb": [
        ("md", "# 1. Automates finis : algorithmes fondamentaux\n\n"
               "Démonstration du **niveau 1** du projet `automata_extensions` (extension "
               "d'automata-lib 9.2.0). Deux automates servent d'exemples : `d` (nombre de *a* "
               "multiple de 3) et `n` (NFA avec une ε-transition)."),
        ("code", FIXTURES),
        ("code", "d  # affichage automatique (SVG) dans Jupyter"),
        ("code", "n"),
        ("md", "## Parcours, accessibilité, émondage"),
        ("code", "d.dfs(), d.dfs(recursive=True), n.bfs(), n.bfs_levels()"),
        ("code", "a = ExtendedDFA.from_regex('ab').complete()\n"
                 "print(sorted(a.states), sorted(a.useful_states()))\n"
                 "a.trim()"),
        ("md", "## Composantes fortement connexes, cycles, vide et infini"),
        ("code", "deux = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={'a', 'b'},\n"
                 "    transitions={0: {'a': 1}, 1: {'a': 0, 'b': 2}, 2: {'a': 3}, 3: {'a': 2}},\n"
                 "    initial_state=0, final_states={3}, allow_partial=True)\n"
                 "print(deux.strongly_connected_components('tarjan'))\n"
                 "print(deux.strongly_connected_components('kosaraju'))\n"
                 "deux.find_cycle(0), deux.is_empty(), deux.is_infinite()"),
        ("md", "## Reconnaissance et traces"),
        ("code", "print(d.run('abba'))\nprint(d.run('aab').table())\nprint(n.run('ab'))"),
        ("code", "d.animate_in_notebook('abaab')  # animation interactive"),
        ("md", "## Complétion, complémentaire, déterminisation"),
        ("code", "p = ExtendedDFA.from_regex('ab*')\nprint(p.is_complete())\np.complete()"),
        ("code", "c = d.complement()\nc.accepts('a'), c.accepts('aaa')"),
        ("code", "print(sorted(n.epsilon_closure('p')))\nn.determinize().rename_states()"),
        ("code", "n.remove_epsilon_transitions()"),
        ("md", "## Produit, inclusion, égalité, isomorphisme, contre-exemple"),
        ("code", "pair_a = ExtendedDFA.from_regex('(b*ab*a)*b*')\n"
                 "fin_b = ExtendedDFA.from_regex('(a|b)*b')\n"
                 "inter = pair_a.product(fin_b, 'intersection')\n"
                 "inter.accepts('aab'), inter.accepts('ab'), pair_a.language_subset(fin_b)"),
        ("code", "ExtendedDFA.from_regex('a*').distinguishing_word(ExtendedDFA.from_regex('a*|b'))"),
        ("code", "d.is_isomorphic(d.rename_states({'0': 'x', '1': 'y', '2': 'z'}))"),
        ("md", "## Minimisation"),
        ("code", "m = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={'a'},\n"
                 "    transitions={0: {'a': 1}, 1: {'a': 2}, 2: {'a': 3}, 3: {'a': 0}},\n"
                 "    initial_state=0, final_states={0, 2})\n"
                 "print(m.pair_table())\nprint(m.equivalence_classes())\nm.minimize()"),
        ("code", "n.brzozowski_minimize()"),
        ("md", "## Exports"),
        ("code", "print(d.dot())"),
        ("code", "print(d.tikz())"),
    ],
    "02_expressions_et_conversions.ipynb": [
        ("md", "# 2. Expressions régulières et conversions\n\n"
               "Démonstration du **niveau 2** : opérations sur les langages, dérivées de "
               "Brzozowski, Thompson, positions, élimination d'états et lemme d'Arden."),
        ("code", FIXTURES),
        ("md", "## L'arbre syntaxique d'une expression"),
        ("code", "from automata_extensions.regex import parse_regex, thompson, brzozowski_dfa\n"
                 "r = parse_regex('(a|b)*abb')\nprint(r.tree())\nr.nullable(), str(r.derivative('a'))"),
        ("code", "str(parse_regex('(a*)*|()|aa*').simplify())"),
        ("md", "## Trois constructions d'automates"),
        ("code", "thompson('(a|b)*abb')"),
        ("code", "r.to_glushkov_nfa()"),
        ("code", "brzozowski_dfa(parse_regex('(ab)*'), {'a', 'b'})"),
        ("code", "print(r.positions().table())\nr.to_dfa(method='positions').rename_states()"),
        ("md", "## Opérations régulières et quotients"),
        ("code", "a = ExtendedDFA.from_regex('a+')\nb = ExtendedDFA.from_regex('b|ab')\n"
                 "c = a.concatenation(b)\nc.accepts('aab'), a.star().accepts('')"),
        ("code", "q = d.left_quotient_word('a')\nq.accepts('aa'), d.right_quotient_word('ab').accepts('a')"),
        ("md", "## Automate → expression régulière"),
        ("code", "print(d.to_regex_elimination())\nprint(d.to_regex_arden())\nprint(d.best_regex())"),
        ("code", "print(d.arden_steps())"),
        ("code", "print(ExtendedDFA.from_regex('ab*').elimination_steps())"),
    ],
    "03_grammaires_et_algebre.ipynb": [
        ("md", "# 3. Grammaires, algèbre et langages\n\n"
               "Démonstration du **niveau 3** : grammaires et arbres de dérivation, "
               "Myhill–Nerode, résiduels, morphismes, monoïde syntaxique ; puis l'interface "
               "`Language` et le générateur d'exercices."),
        ("code", FIXTURES),
        ("md", "## Grammaires"),
        ("code", "from automata_extensions.grammar import Grammar\n"
                 "g = Grammar.from_string('E -> E+T | T\\nT -> T*F | F\\nF -> (E) | a')\n"
                 "print(type(g).__name__, g.chomsky_type())\n"
                 "tree = g.parse('a+a*a')\nprint(tree.leftmost_derivation_string())\ntree"),
        ("code", "print(Grammar.from_string('S -> aSb | ab').to_cnf())"),
        ("code", "print(d.to_grammar())\nd.derivation_tree('aaa').sequence()"),
        ("code", "Grammar.from_string('S -> aS | bA\\nA -> bA | ε').to_nfa()"),
        ("code", "pda = Grammar.from_string('S -> aSb | ε').to_pda()\nprint(pda.trace_table('aabb'))"),
        ("md", "## Myhill–Nerode, résiduels, monoïde syntaxique"),
        ("code", "print(d.myhill_nerode_partition().table())\n"
                 "d.residual_automaton(names='words')"),
        ("code", "m = d.syntactic_monoid()\nprint(m.cayley_table())\n"
                 "m.is_group(), m.is_aperiodic(), d.is_star_free()"),
        ("code", "big = ExtendedDFA(states=set(range(6)), input_symbols={'a', 'b'},\n"
                 "    transitions={i: {'a': (i + 1) % 6, 'b': i} for i in range(6)},\n"
                 "    initial_state=0, final_states={0, 3})\n"
                 "big.find_morphism_to(d)"),
        ("md", "## L'interface Language"),
        ("code", "from automata_extensions import Language\n"
                 "L = Language.from_regex('(a|b)*abb')\nM = Language.from_words(['abb', 'b'])\n"
                 "'aabb' in L, (L & M).enumerate(5), M <= L, L.reverse().to_regex()"),
        ("md", "## Générateur d'exercices"),
        ("code", "from automata_extensions import ExerciseGenerator\n"
                 "print(ExerciseGenerator(seed=3).minimization().with_solution())"),
    ],
}


def main():
    for name, cells in NOTEBOOKS.items():
        nb = new_notebook()
        nb.cells = [new_markdown_cell(src) if kind == "md" else new_code_cell(src)
                    for kind, src in cells]
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3",
                                     "language": "python"}
        ExecutePreprocessor(timeout=120, kernel_name="python3").preprocess(
            nb, {"metadata": {"path": str(OUT)}})
        nbformat.write(nb, OUT / name)
        print("written", name)


if __name__ == "__main__":
    main()
