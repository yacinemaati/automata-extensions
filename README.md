# automata_extensions

**Extension pédagogique de la bibliothèque Python [automata-lib](https://github.com/caleb531/automata) (version 9.2.0)**
pour l'étude des automates finis, des expressions régulières, des grammaires et des langages réguliers.

Projet individuel — L2 Informatique, Université Grenoble Alpes — **Yacine Maati** (MAATI_Yacine).

![Automate des mots dont le nombre de a est multiple de 3](docs/images/d.svg)

---

## Sommaire

1. [Présentation](#présentation)
2. [Fonctionnalités](#fonctionnalités)
3. [Architecture](#architecture)
4. [Installation](#installation)
5. [Démarrage rapide](#démarrage-rapide)
6. [Exemples d'utilisation](#exemples-dutilisation)
7. [Tests](#tests)
8. [Documentation, notebooks et vidéo](#documentation-notebooks-et-vidéo)
9. [Corrections apportées à automata-lib](#corrections-apportées-à-automata-lib)
10. [Licence et crédits](#licence-et-crédits)

---

## Présentation

`automata-lib` fournit les classes de base des automates (`DFA`, `NFA`, `GNFA`, automates à pile,
machines de Turing) et quelques opérations. **`automata_extensions`** les étend, **sans modifier
une seule ligne d'automata-lib**, avec les algorithmes vus en cours de théorie des langages :

* parcours de graphes, accessibilité, émondage, composantes fortement connexes, cycles ;
* simulation pas à pas avec traces lisibles (`q0 → q1 → q4 → q2 → accept`) et animation HTML ;
* complétion, complémentaire, déterminisation, ε-fermeture, minimisation (Moore, Brzozowski) ;
* produit paresseux, inclusion, égalité de langages, isomorphisme, mot contre-exemple ;
* expressions régulières sous forme d'arbre (AST) : simplification, dérivées de Brzozowski,
  positions (Glushkov), constructions de Thompson et d'Aho–Sethi–Ullman ;
* automate → expression régulière par élimination d'états **et** par le lemme d'Arden ;
* grammaires de la hiérarchie de Chomsky : analyse d'Earley, arbres de dérivation, forme normale
  de Chomsky, CYK, conversion grammaire ↔ automate, grammaire → automate à pile ;
* algèbre : classes de Myhill–Nerode, résiduels, morphismes, monoïde syntaxique ;
* une interface `Language` (opérations ensemblistes sur des langages réguliers) ;
* un générateur d'exercices corrigés ;
* des exports DOT, SVG, PNG, PDF, TikZ et LaTeX.

Principes suivis (cahier des charges du projet) :

* **héritage + mixins** : 95 % des algorithmes sont écrits **une seule fois**, au niveau `FA`, et
  servent aux DFA, NFA (avec ou sans ε-transitions) et GNFA ;
* **immuabilité** : aucune méthode ne modifie l'automate ; chaque transformation renvoie un nouvel
  automate, ce qui permet d'enchaîner les appels : `dfa.trim().minimize().to_regex_elimination()` ;
* **code pédagogique** : chaque méthode a une docstring (paramètres, retour, **complexité**,
  exemple exécutable), les algorithmes suivent le cours plutôt que l'optimisation prématurée ;
* **pas de collision de noms** avec automata-lib : une méthode qui n'a pas le même sens qu'une
  méthode existante reçoit un autre nom (`product`, `epsilon_union`, `left_quotient_word`...).

## Fonctionnalités

Les 62 points du sujet sont tous traités. Méthodes disponibles sur `ExtendedDFA`, `ExtendedNFA`
(et, quand cela a un sens, `ExtendedGNFA`) :

### Niveau 1 — algorithmes fondamentaux

| N° | Fonctionnalité | Méthode(s) |
|---|---|---|
| 1–2 | Parcours en profondeur (itératif et récursif), en largeur | `dfs(start, recursive)`, `bfs(start)`, `bfs_levels()` |
| 3–9 | États accessibles, co-accessibles, utiles, émondage | `accessible_states()`, `coaccessible_states()`, `useful_states()`, `trim()`, `is_trim()` |
| 10–12 | Composantes fortement connexes (Tarjan, Kosaraju), cycles | `strongly_connected_components(algorithm)`, `has_cycle()`, `has_cycle_from(q)`, `find_cycle(q)` |
| 13–14 | Langage vide, langage infini | `is_empty()`, `is_finite()`, `is_infinite()` |
| 15–16 | Reconnaissance, trace d'exécution | `accepts(w)`, `run(w)`, `trace(w)`, `execution_trace(w)`, `accepting_path(w)` |
| 17–19 | Atteignables, prédécesseurs, sous-automate induit | `reachable_states(q)`, `successor_states(q)`, `predecessor_states(q, transitive)`, `induced_subautomaton(S)` |
| 20–22 | Complétude, complétion, complémentaire | `is_complete()`, `complete(sink)`, `complement()` |
| 23–26 | Produit paresseux, inclusion, égalité, isomorphisme | `product(other, operation)`, `language_subset`, `language_equals`, `is_equivalent`, `find_isomorphism`, `is_isomorphic` |
| 27–28 | Langage préfixe-clos, plus grand sous-langage préfixe-clos | `is_prefix_closed()`, `prefix_closed_sublanguage()` |
| 29–32 | États distinguables, classes de Myhill–Nerode, minimalité, minimisation | `distinguishable_pairs()`, `pair_table()`, `equivalence_classes()`, `refinement_steps()`, `is_minimal()`, `minimize()`, `brzozowski_minimize()` |
| 33–37 | Déterminisme, ε-fermeture, déterminisation, miroir, suppression des ε | `is_deterministic()`, `epsilon_closure(S)`, `determinize()`, `reverse()`, `remove_epsilon_transitions()` |
| 38–39 | Langage universel, élimination d'états sur ε-NFA normalisé | `is_universal()`, `normalize()`, `to_regex_elimination(order)`, `elimination_steps()` |
| 40–41 | Export DOT, SVG/PNG/PDF, TikZ/LaTeX | `dot()`, `svg()`, `png()`, `pdf()`, `tikz()`, `latex()`, `graph()`, `animate(w)` |

### Niveau 2 — opérations sur les langages et conversions

| N° | Fonctionnalité | Méthode(s) |
|---|---|---|
| 42–44 | Union, intersection, différence | `product(other, 'union' / 'intersection' / 'difference')`, `epsilon_union(other)` |
| 45–46 | Concaténation, étoile de Kleene | `concatenation(other)`, `star()` |
| 47–48 | Quotients à gauche et à droite par un mot | `left_quotient_word(u)`, `right_quotient_word(u)` |
| 49–50 | Dérivées de Brzozowski, automate des dérivées | `parse_regex(r).derivative(a)`, `brzozowski_dfa(r)`, `Regex.to_dfa()` |
| 51 | Construction de Thompson | `thompson(r)`, `ExtendedNFA.from_regex_thompson(r)` |
| 52 | NFA → DFA | `determinize()`, `to_dfa()` |
| 53 | DFA → expression régulière par élimination d'états | `to_regex_elimination(order)`, `to_regex_optimum()` |
| 54 | DFA → expression régulière par Arden | `to_regex_arden(order)`, `arden_steps()`, `to_regex_arden_optimum()` |

### Niveau 3 — grammaires et algèbre

| N° | Fonctionnalité | Méthode(s) |
|---|---|---|
| 55 | Automate ↔ grammaire régulière | `to_grammar()`, `to_left_grammar()`, `Grammar.to_nfa()`, `ExtendedNFA.from_grammar_string(text)` |
| 56 | Arbres de dérivation | `Grammar.parse(w)` → `ParseTree` (`draw()`, `to_dot()`, `to_svg()`, dérivations gauche/droite), `derivation_tree(w)` |
| 57–58 | Lemme d'Arden, systèmes d'équations | `arden(A, B)`, `LinearSystem`, `equations()`, `solve_with_steps()` |
| 59 | Classes de Myhill–Nerode (sur les mots) | `myhill_nerode_partition()`, `myhill_nerode_classes()` |
| 60 | Automate des résiduels | `residuals()`, `residual_automaton(names)` |
| 61 | Morphismes | `is_morphism_to(other, h)`, `find_morphism_to(other)`, `quotient_by(h)`, `project(h)`, `inverse_project(h)` |
| 62 | Monoïde syntaxique | `syntactic_monoid()`, `transition_monoid()` (`cayley_table()`, `idempotents()`, `is_aperiodic()`), `is_star_free()` |

### En plus

* **`Language`** : `accepts`, `to_dfa`, `to_nfa`, `to_regex`, `to_grammar`, `to_cfg`, `union`, `intersection`,
  `difference`, `complement`, `concatenate`, `star`, `reverse`, `shuffle`, quotients, `enumerate`,
  opérateurs `| & - ^ ~ +` et comparaisons `== <= <`.
* **Grammaires** : `Grammar`, `RegularGrammar`, `ContextFreeGrammar`, `ContextSensitiveGrammar`,
  `UnrestrictedGrammar` ; `derive`, `leftmost_derivation`, `rightmost_derivation`, `parse`,
  `remove_useless`, `remove_epsilon`, `remove_unit`, `simplify`, `to_cnf`, `cyk`, `to_regex`,
  `to_nfa`, `to_pda`.
* **Automates à pile** : `ExtendedNPDA` / `ExtendedDPDA` avec `trace(w)` (contenu de la pile à chaque étape).
* **Mots** : `shortest_words()`, `iter_words()`, `words(n)`, `distinguishing_word(other)` (contre-exemple
  le plus court), `synchronized_product(other)` (composition parallèle).
* **Exercices** : `ExerciseGenerator(seed).sheet()` produit énoncés et corrigés (reconnaissance,
  déterminisation, minimisation, expression ↔ automate, équivalence, complémentaire).

## Architecture

```
automata_extensions/
├── fa/                      automates finis
│   ├── base.py              ExtendedFA(<mixins...>, FA)
│   ├── dfa.py / nfa.py / gnfa.py   ExtendedDFA(ExtendedFA, DFA), ...
│   └── mixins/              un mixin par domaine, sans __init__ ni état
│       ├── core.py          vue normalisée δ(p, a) = ensemble d'états (DFA, NFA, GNFA)
│       ├── traversal.py  accessibility.py  scc.py  simulation.py
│       ├── transformation.py  relations.py  minimization.py
│       ├── language_operations.py  conversions.py  words.py
│       ├── grammaire.py  algebra.py  visualisation.py  animation.py
├── regex/                   AST, analyseur, simplification, dérivées, positions, Thompson
├── equations/               lemme d'Arden, systèmes d'équations linéaires
├── grammar/                 grammaires, notation texte, Earley, arbres de dérivation
├── pda/                     traces des automates à pile
├── language.py              interface Language
├── exercises.py             générateur d'exercices
└── utils/                   ordre déterministe des états, correctif d'automata-lib
```

```python
class ExtendedFA(AccessibilityMixin, SCCMixin, SimulationMixin, TransformationMixin,
                 MinimizationMixin, RelationsMixin, LanguageOperationsMixin, ConversionsMixin,
                 GrammaireMixin, AlgebraMixin, WordsMixin, VisualisationMixin, AnimationMixin,
                 TraversalMixin, CoreMixin, FA): ...

class ExtendedDFA(ExtendedFA, DFA): ...
class ExtendedNFA(ExtendedFA, NFA): ...
class ExtendedGNFA(ExtendedFA, GNFA): ...
```

Chaque mixin s'appuie uniquement sur la vue normalisée fournie par `CoreMixin`
(`_delta()[p][a]` = ensemble des états atteints depuis `p` en lisant `a`, `''` pour ε) : un même
algorithme fonctionne donc sur toutes les sortes d'automates.

## Installation

**Prérequis**

| Outil | Version |
|---|---|
| Python | ≥ 3.9 (développé et testé avec Python 3.14) |
| automata-lib | **9.2.0** (version imposée, installée automatiquement) |
| graphviz (paquet Python) | ≥ 0.20 |
| Graphviz (logiciel) | facultatif, nécessaire uniquement pour SVG/PNG/PDF |

```bash
git clone https://github.com/<votre-compte>/automata_extensions.git
cd automata_extensions
python -m venv .venv
# Windows : .venv\Scripts\activate      Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Graphviz (logiciel) : `winget install Graphviz.Graphviz` (Windows), `sudo apt install graphviz`
(Debian/Ubuntu) ou `brew install graphviz` (macOS). Sous Windows, si `dot` n'est pas dans le PATH,
la bibliothèque cherche automatiquement `C:\Program Files\Graphviz\bin`. Sans Graphviz, toutes les
fonctionnalités restent disponibles sauf le rendu d'images (`dot()`, `tikz()` et `latex()`
fonctionnent toujours, ce sont des exports texte).

## Démarrage rapide

```python
from automata_extensions.fa import ExtendedDFA, ExtendedNFA

# d : mots sur {a, b} dont le nombre de a est multiple de 3 (fixture de la documentation)
d = ExtendedDFA(
    states={"0", "1", "2"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"},
                 "1": {"a": "2", "b": "1"},
                 "2": {"a": "0", "b": "2"}},
    initial_state="0", final_states={"0"},
)

print(d.run("abba"))        # 0 → 1 → 1 → 1 → 2 → reject
d.accepts("aaab")           # True
d.is_minimal()              # True
d.to_regex_arden()          # '(ab*ab*a|b)*'
d.myhill_nerode_classes()   # ['ε', 'a', 'aa']
len(d.syntactic_monoid())   # 3
```

Toutes les méthodes d'automata-lib restent disponibles (`accepts_input`, `minify`, `isempty`, ...).

## Exemples d'utilisation

### Simulation et traces

```python
print(d.run("aab").table())
# step | read | state(s)
# -----+------+---------
#    0 |      | 0
#    1 |  a   | 1
#    2 |  a   | 2
#    3 |  b   | 2
# => reject

d.trace("ab")               # [('0', 'a', '1'), ('1', 'b', '1')]
d.animate("abaab", "animation.html")   # page HTML autonome, lecture pas à pas
```

![Exécution de aab mise en évidence](docs/images/d_highlight.svg)

### NFA, ε-fermeture et déterminisation

```python
n = ExtendedNFA(
    states={"p", "q", "r"}, input_symbols={"a", "b"},
    transitions={"p": {"a": {"p", "q"}, "": {"r"}},
                 "q": {"b": {"q"}},
                 "r": {"a": {"r"}}},
    initial_state="p", final_states={"q", "r"},
)
n.epsilon_closure("p")                 # frozenset({'p', 'r'})
dfa = n.determinize().rename_states()  # construction des sous-ensembles
n.remove_epsilon_transitions()         # même langage, sans ε-transition
n.shortest_words(), n.words(2)         # ([''], ['', 'a', 'aa', 'ab'])
```

| NFA `n` | DFA obtenu |
|---|---|
| ![n](docs/images/n.svg) | ![n déterminisé](docs/images/n_determinized.svg) |

### Émondage et minimisation

```python
m = ExtendedDFA.from_regex("(a|b)*abb")
print(m.pair_table())      # table des paires distinguables (numéro de l'étape)
m.equivalence_classes()
m.minimize()               # Moore
m.brzozowski_minimize()    # det(rev(det(rev(A))))

# chaînage (immuabilité) :
regex = d.trim().minimize().to_regex_elimination()
```

| Automate avec puits et état inaccessible | Après `trim()` |
|---|---|
| ![avec puits](docs/images/with_sink.svg) | ![émondé](docs/images/with_sink_trim.svg) |

### Comparaison de langages et contre-exemple

```python
a = ExtendedDFA.from_regex("a*")
b = ExtendedDFA.from_regex("a*|b")
a.language_subset(b), a.language_equals(b)   # (True, False)
a.distinguishing_word(b)                     # 'b'  (mot le plus court dans un seul des deux)
p = a.product(b, "symmetric_difference")     # produit paresseux
```

### Expressions régulières

```python
from automata_extensions.regex import parse_regex, thompson

r = parse_regex("(a|b)*abb")
r.nullable()                   # False
str(r.derivative("a"))         # '(a|b)*abb|bb'
r.to_dfa()                     # automate des dérivées de Brzozowski
r.to_dfa(method="positions")   # followpos (Aho–Sethi–Ullman)
r.to_glushkov_nfa()            # automate des positions
thompson(r)                    # construction de Thompson
```

### Automate → expression : élimination et Arden

```python
d.to_regex_elimination()   # 'b*|b*ab*a(ab*ab*a|b)*ab*'
d.to_regex_arden()         # '(ab*ab*a|b)*'
print(d.arden_steps())     # système d'équations et chaque application du lemme d'Arden
d.best_regex()             # expression la plus courte trouvée (plusieurs ordres d'élimination)
```

### Grammaires

```python
from automata_extensions.grammar import Grammar

g = Grammar.from_string("""
E -> E+T | T
T -> T*F | F
F -> (E) | a
""")
g.chomsky_type()                         # 2 (hors-contexte)
tree = g.parse("a+a*a")                  # analyseur d'Earley
print(tree.leftmost_derivation_string())
# E ⇒ E+T ⇒ T+T ⇒ F+T ⇒ a+T ⇒ a+T*F ⇒ a+F*F ⇒ a+a*F ⇒ a+a*a
print(tree.draw())                       # arbre en ASCII ; tree.to_svg() pour une image
g.to_cnf().cyk("a+a")[0]                 # True

Grammar.from_string("S -> aS | b").to_nfa()   # grammaire régulière → automate
print(d.to_grammar())                         # automate → grammaire linéaire droite
# 0 → a1 | b0 | ε
# 1 → a2 | b1
# 2 → a0 | b2
pda = Grammar.from_string("S -> aSb | ε").to_pda()
print(pda.trace_table("aabb"))                # contenu de la pile à chaque étape
```

![Arbre de dérivation de a+a*a](docs/images/parse_tree.svg)

### Algèbre : Myhill–Nerode, résiduels, monoïde syntaxique

```python
print(d.myhill_nerode_partition().table())
sorted(d.residual_automaton(names="words").states)   # ['L', 'aa⁻¹L', 'a⁻¹L']
m = d.syntactic_monoid()
print(m.cayley_table())
#    | ε   a   aa
# ----------------
# ε  | ε   a   aa
# a  | a   aa  ε
# aa | aa  ε   a
m.is_group(), m.is_aperiodic()               # (True, False) : langage non sans étoile
d.is_morphism_to(d, {"0": "0", "1": "1", "2": "2"})   # True
d.project({"a": "x", "b": None}).accepts("xxx")        # True
```

### L'interface `Language`

```python
from automata_extensions import Language

L = Language.from_regex("(a|b)*abb")
M = Language.from_words(["abb", "b"])
"aabb" in L                  # True
(L & M).enumerate(5)         # ['abb']
M <= L                       # False
L.reverse().to_regex()       # 'bba(a|b)*'
L.enumerate(4)               # ['abb', 'aabb', 'babb']
```

### Générateur d'exercices

```python
from automata_extensions import ExerciseGenerator

for exercice in ExerciseGenerator(seed=42).sheet():
    print(exercice.with_solution())
```

### Exports

```python
print(d.dot())          # Graphviz DOT
d.svg("d.svg")          # SVG (aussi png(), pdf())
print(d.tikz())         # TikZ pour LaTeX (bibliothèque automata)
d.latex()               # document LaTeX autonome
```

## Tests

```bash
python -m pytest            # tests unitaires + exemples des docstrings (doctests)
python -m pytest -q tests   # tests unitaires seuls
```

* **467 tests** (363 tests unitaires et 104 exemples de docstrings), tous verts ;
* pour chaque algorithme : cas nominal, cas limite, langage vide, automate à un état,
  états inaccessibles, état puits, plusieurs composantes ;
* **tests croisés** avec automata-lib (minimisation, complémentaire, déterminisation, opérations)
  et avec un oracle indépendant qui énumère tous les mots courts ;
* tests aléatoires reproductibles (graines fixées) pour les conversions automate ↔ expression ;
* code vérifié avec `pycodestyle --max-line-length=100` et `pyflakes`.

## Documentation, notebooks et vidéo

* **Documentation PDF exhaustive** : [`docs/documentation_automata_extensions.pdf`](docs/documentation_automata_extensions.pdf)
  — chaque classe et chaque fonction, avec un exemple minimal à copier-coller et sa sortie réelle.
* **Notebooks de démonstration** : dossier [`notebooks/`](notebooks/).
* **Compte rendu du projet** : [`docs/COMPTE_RENDU.md`](docs/COMPTE_RENDU.md) (réalisations, choix,
  difficultés, vérification, limites).
* **Images** du README : régénérées par `python examples/generate_images.py` ; notebooks par
  `python examples/make_notebooks.py` ; PDF par `python docs/build_documentation.py`.
* **Vidéo de présentation** : `video/MAATI_Yacine.mp4` (copie de la vidéo publiée sur YouTube).

## Corrections apportées à automata-lib

automata-lib n'est jamais modifiée ; deux problèmes sont contournés à l'import du paquet :

1. **`cached_method` et le ramasse-miettes** : sous Python ≥ 3.12, `(d - d).isempty()` lève
   `RuntimeError: Bound object has been garbage collected`, car le cache ne garde qu'une référence
   faible vers l'automate temporaire. `automata_extensions.utils.patch_cached_method()` (appliqué
   automatiquement) garde une référence forte pendant l'appel.
2. **`input_parameters` et `__slots__`** : les mixins déclarent `__slots__ = ()`, et
   `input_parameters` est redéfini pour parcourir tout le MRO ; `copy()` et les constructions
   d'automata-lib fonctionnent donc sur les classes étendues.

## Licence et crédits

* Ce projet est distribué sous **licence MIT** (fichier [`LICENSE`](LICENSE)), comme la bibliothèque
  qu'il étend ; la notice de copyright d'origine est conservée.
* **Bibliothèque d'origine** : [automata-lib](https://github.com/caleb531/automata), © 2016-2025
  **Caleb Evans** et contributeurs — documentation : <https://caleb531.github.io/automata/>.
* **Extension** `automata_extensions` : © 2026 **Yacine Maati**, L2 Informatique, Université Grenoble Alpes.
