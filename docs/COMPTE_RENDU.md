# Compte rendu du projet automata_extensions

Yacine Maati (MAATI_Yacine) — L2 Informatique, Université Grenoble Alpes.

## 1. Ce qui a été réalisé

| Domaine | Points du sujet | Où |
|---|---|---|
| Parcours DFS/BFS, voisinages, sous-automate induit | 1, 2, 17–19 | `fa/mixins/traversal.py`, `accessibility.py` |
| Accessibilité, co-accessibilité, utiles, émondage | 3–9 | `fa/mixins/accessibility.py` |
| CFC (Tarjan, Kosaraju), cycles, vide, infini | 10–14 | `fa/mixins/scc.py` |
| Reconnaissance, traces, animation HTML | 15, 16 | `fa/mixins/simulation.py`, `animation.py`, `words.py` |
| Complétude, complétion, complémentaire, universalité | 20–22, 38 | `fa/mixins/transformation.py` |
| Produit paresseux, inclusion, égalité, isomorphisme | 23–26, 42–44 | `fa/mixins/relations.py` |
| Préfixe-clos | 27, 28 | `fa/mixins/language_operations.py` |
| Distinguabilité, classes, minimalité, minimisation (Moore, Brzozowski) | 29–32 | `fa/mixins/minimization.py` |
| Déterminisme, ε-fermeture, déterminisation, miroir, suppression des ε | 33–37, 52 | `fa/mixins/core.py`, `transformation.py` |
| Élimination d'états sur ε-NFA normalisé | 39, 53 | `fa/mixins/conversions.py` |
| Exports DOT, SVG/PNG/PDF, TikZ/LaTeX | 40, 41 | `fa/mixins/visualisation.py` |
| Concaténation, étoile, quotients | 45–48 | `fa/mixins/language_operations.py` |
| Dérivées et automate de Brzozowski, Thompson, positions | 49–51 | `regex/` |
| Arden, systèmes d'équations | 54, 57, 58 | `equations/arden.py`, `conversions.py` |
| Grammaires ↔ automates, arbres de dérivation | 55, 56 | `grammar/`, `fa/mixins/grammaire.py` |
| Myhill–Nerode, résiduels, morphismes, monoïde syntaxique | 59–62 | `fa/mixins/algebra.py` |

**En plus du sujet :** interface `Language` (§2.3), hiérarchie de grammaires avec Earley, FNC
et CYK, traces d'automates à pile avec la pile (§2.5), générateur d'exercices corrigés (§2.5),
mot contre-exemple le plus court (§2.5), produit synchronisé, mots les plus courts sans
déterminisation complète, alias des noms de la documentation de référence
(`is_included_in`, `is_isomorphic_to`, `execution_trace`, `predecessors_graph`...).

## 2. Choix de conception

* **Une vue normalisée des transitions** (`CoreMixin._delta()`) : chaque algorithme est écrit une
  fois et fonctionne sur DFA, NFA (avec ε) et, quand cela a un sens, GNFA.
* **Immuabilité** : les automates d'automata-lib sont gelés ; nos méthodes construisent toujours
  un nouvel automate (`_new_dfa`, `_new_nfa`), ce qui rend les appels chaînables.
* **Ordre déterministe** (`utils/ordering.py`) : les états hétérogènes (entiers, chaînes,
  ensembles, paires) sont triés de façon stable, si bien que toutes les sorties (traces, tables,
  expressions) sont reproductibles — indispensable pour les doctests et la documentation.
* **Noms sans collision** : une méthode qui aurait un autre sens qu'une méthode d'automata-lib
  porte un autre nom ; les méthodes redéfinies (`complement`, `reverse`) gardent la même
  signature et le même sens.
* **Produit sur des alphabets différents** : un état absent (None) joue le rôle du puits ;
  inutile de compléter les automates avant.
* **Minimisation** : le résultat est complet si l'entrée l'est, partiel sinon (le puits ajouté
  pour le calcul est retiré).

## 3. Difficultés rencontrées et solutions

1. **Bug de `cached_method` d'automata-lib** sous Python ≥ 3.12 : `(d - d).isempty()` levait
   `RuntimeError: Bound object has been garbage collected`. Correctif à l'import
   (`utils/patches.py`) qui garde une référence forte vers l'automate pendant l'appel.
2. **`input_parameters` et `__slots__`** : les mixins vides cassaient `copy()` ; la propriété est
   redéfinie pour parcourir tout le MRO.
3. **Ambiguïtés de la notation des grammaires** : `CB -> BC` (deux symboles) contre
   `Expr -> ...` (un nom) ; `a1` (terminal + non-terminal « 1 ») dans les grammaires produites
   depuis un automate. Règle documentée : une partie gauche est un nom si c'est un mot
   capitalisé ou s'il n'a pas de majuscule ; les noms connus sont reconnus même collés.
4. **Brzozowski** : la première version passait par `reverse()` (nouvel état initial avec des
   ε-transitions), ce qui ajoutait un sous-ensemble et faussait le théorème. Corrigé en
   déterminisant le miroir directement depuis l'ensemble des états finaux.
5. **Grammaires non linéaires mais régulières** (`S -> AB`) : résolues composante par composante
   (non-terminaux mutuellement récursifs), par Arden à droite ou sur le miroir à gauche ; refus
   explicite (`NotStronglyRegularError`) sinon.

## 4. Vérification

* **467 tests verts** : 363 tests unitaires (`tests/`) et 104 exemples de docstrings exécutés.
* Cas exigés par le sujet couverts pour chaque algorithme : nominal, limite, langage vide, un
  seul état, états inaccessibles, puits, plusieurs composantes.
* **Tests croisés** avec automata-lib (minimisation `minify`, complémentaire, union/intersection/
  différence, déterminisation, Thompson) et avec un **oracle indépendant** qui énumère tous les
  mots courts ; aller-retours automate → expression → automate sur des automates aléatoires.
* `pycodestyle --max-line-length=100` et `pyflakes` : aucun avertissement sur le paquet et les
  tests.
* Documentation PDF : chaque exemple est exécuté à la génération ; la génération échoue si un
  élément public n'est pas documenté (338 entrées).

## 5. Limites connues

* L'expression régulière « la plus courte » est heuristique (plusieurs ordres d'élimination) :
  trouver une expression minimale est PSPACE-difficile.
* L'appartenance pour une grammaire de type 0 est une recherche bornée (problème indécidable) ;
  elle est exacte pour les types 1, 2 et 3.
* La simplification des expressions applique des règles locales ; elle ne trouve pas toujours la
  forme la plus simple (par exemple `(aa*b|b)*aa*` au lieu de `(a|b)*a`).
* Le rendu SVG/PNG/PDF nécessite le logiciel Graphviz ; les exports DOT, TikZ et LaTeX non.

## 6. Contenu du dépôt

```
automata_extensions/   le paquet (≈ 8 700 lignes, docstrings comprises)
tests/                 363 tests pytest
notebooks/             3 notebooks exécutés (niveaux 1, 2, 3)
docs/                  documentation PDF + HTML, script de génération, images, ce compte rendu,
                       script de la vidéo
examples/              génération des images et des notebooks, animation HTML d'exemple
README.md              présentation en français
LICENSE                MIT (copyright d'automata-lib conservé)
requirements.txt, pyproject.toml
video/                 copie de la vidéo (à ajouter)
```
