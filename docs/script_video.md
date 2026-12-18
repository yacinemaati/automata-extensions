# Script de la vidéo — MAATI_Yacine

Durée visée : **40 à 45 minutes** (fourchette imposée : 30 à 60 min). Ton professionnel,
écran partagé (VS Code ou Jupyter), voix posée. Titre de la vidéo sur YouTube : **MAATI_Yacine**.
Commentaire épinglé : lien vers le dépôt GitHub.

## Avant d'enregistrer

* Fermer les notifications, agrandir la police de l'éditeur (≥ 16 pt) et du terminal.
* Ouvrir à l'avance : le dépôt dans VS Code, les 3 notebooks dans Jupyter
  (`jupyter notebook notebooks/`), le PDF, la page `examples/animation_d.html`, un terminal.
* Vérifier une dernière fois : `python -m pytest -q` (467 tests verts).
* Micro testé, enregistrement en 1080p (OBS Studio par exemple), une prise par partie : on
  peut couper entre les parties.

---

## 1. Introduction — 3 min

**À l'écran :** README sur GitHub.

* « Bonjour, je suis Yacine Maati, en L2 Informatique à l'UGA. Je présente mon projet :
  `automata_extensions`, une extension pédagogique de la bibliothèque Python automata-lib,
  version 9.2.0. »
* Le but : ajouter à automata-lib les algorithmes du cours de langages formels, sans modifier
  la bibliothèque d'origine, avec un code lisible, testé et documenté.
* Plan : architecture, niveau 1, niveau 2, niveau 3, tests, documentation, bilan.

## 2. Architecture et choix de conception — 6 min

**À l'écran :** arborescence du dépôt, puis `automata_extensions/fa/base.py` et
`fa/mixins/core.py`.

* Héritage + mixins : `ExtendedDFA(ExtendedFA, DFA)` ; `ExtendedFA` regroupe 15 mixins, un par
  domaine (parcours, accessibilité, minimisation...). Montrer qu'un mixin n'a ni `__init__` ni
  état (`__slots__ = ()`).
* L'idée clé : `CoreMixin._delta()` donne une **vue unique** des transitions (DFA, NFA, GNFA)
  → chaque algorithme est écrit **une seule fois** au niveau FA.
* Immuabilité : automata-lib gèle ses automates ; toutes nos méthodes renvoient un nouvel
  automate → chaînage `d.trim().minimize().to_regex_elimination()` (le montrer en direct).
* Pas de collision de noms : `product` au lieu de redéfinir `union` avec un autre sens,
  `left_quotient_word` car `left_quotient` existe déjà dans automata-lib avec un automate en
  argument.
* Deux bugs d'automata-lib contournés (`utils/patches.py`) : montrer `(d - d).isempty()` qui
  plantait sous Python 3.12+ (« Bound object has been garbage collected ») et expliquer la
  correction (référence forte pendant l'appel).

## 3. Niveau 1 : algorithmes fondamentaux — 12 min

**À l'écran :** `notebooks/01_automates_finis.ipynb`, cellule par cellule.

* Les deux automates d'exemple `d` et `n` (affichage SVG automatique).
* DFS itératif/récursif, BFS, niveaux.
* Accessibles, co-accessibles, utiles, `trim()` : montrer l'automate avant/après.
* Tarjan et Kosaraju donnent les mêmes composantes ; cycles ; vide ; infini (cycle dans la
  partie utile — expliquer pourquoi un cycle sur un puits ne compte pas).
* `run("abba")` → « 0 → 1 → 1 → 1 → 2 → reject », le tableau des étapes, puis
  **l'animation HTML** (ouvrir `examples/animation_d.html`, flèches du clavier).
* Complétion avec un puits ⊥, complémentaire, ε-fermeture, déterminisation (états =
  ensembles), suppression des ε.
* Produit paresseux (seules les paires accessibles sont construites), inclusion, égalité,
  **mot contre-exemple le plus court** (BFS dans le produit), isomorphisme.
* Minimisation : table des paires (numéro de l'étape de séparation), classes, automate
  minimal ; Brzozowski en une ligne.
* Exports : DOT, TikZ (pour un rapport LaTeX), SVG.

## 4. Niveau 2 : expressions régulières et conversions — 9 min

**À l'écran :** `notebooks/02_expressions_et_conversions.ipynb` puis `regex/ast.py`.

* L'AST : `Union`, `Concat`, `Star`... constructeurs « intelligents » (∅ neutre de l'union,
  absorbant de la concaténation), simplification.
* Dérivées de Brzozowski : `derivative('a')`, l'automate des dérivées dont les états **sont**
  des expressions.
* Trois constructions : Thompson, Glushkov (positions), Aho–Sethi–Ullman (followpos) ; montrer
  qu'elles reconnaissent le même langage.
* Union, concaténation, étoile, quotients à gauche et à droite.
* Automate → expression : élimination d'états (montrer `elimination_steps()`), puis le
  système d'équations et le **lemme d'Arden** (`arden_steps()`) ; expliquer que l'ordre
  d'élimination change l'expression mais pas le langage, d'où `best_regex()`.

## 5. Niveau 3 : grammaires et algèbre — 8 min

**À l'écran :** `notebooks/03_grammaires_et_algebre.ipynb`.

* Notation des grammaires, détection automatique du type de Chomsky (3, 2, 1, 0).
* Analyseur d'**Earley** (gère récursivité gauche et ε), arbre de dérivation (dessin SVG),
  dérivations gauche et droite ; forme normale de Chomsky et CYK.
* Grammaire ↔ automate ; une grammaire non linéaire mais régulière (`S -> AB`) convertie par
  substitution + Arden ; refus motivé pour aⁿbⁿ.
* Automate à pile d'une grammaire, trace avec le contenu de la pile.
* Myhill–Nerode (classes nommées par leur plus court mot), automate des résiduels, morphisme
  trouvé automatiquement, monoïde syntaxique (table de Cayley) et théorème de Schützenberger
  (apériodique ⇔ sans étoile).
* L'interface `Language` (opérateurs `| & - ~ +`, égalité sémantique) et le générateur
  d'exercices corrigés.

## 6. Qualité : tests et documentation — 4 min

**À l'écran :** terminal puis PDF.

* `python -m pytest` : 467 tests (363 tests unitaires + 104 exemples de docstrings).
* Types de tests : nominal, limites, langage vide, un état, états inaccessibles, puits,
  plusieurs composantes ; **tests croisés** avec automata-lib et oracle par énumération de
  tous les mots courts ; tests aléatoires à graine fixe.
* `pycodestyle` et `pyflakes` propres ; historique git par étapes.
* La documentation PDF : générée par `docs/build_documentation.py`, qui **exécute chaque
  exemple** et vérifie qu'aucun élément public n'est oublié (338 entrées, 100 pages).

## 7. Conclusion — 2 min

* Les 62 points du sujet sont traités, plus les extras (Language, exercices, PDA, animation).
* Limites et pistes : la recherche d'une expression régulière *minimale* reste heuristique (le
  problème est PSPACE-difficile) ; l'appartenance pour les grammaires de type 0 est une
  recherche bornée (problème indécidable) ; on pourrait ajouter les automates de Büchi ou les
  transducteurs.
* « Merci de votre attention ; le lien du dépôt est en commentaire épinglé. »

---

## Après l'enregistrement

1. Exporter en MP4, nom de fichier `MAATI_Yacine.mp4`.
2. Publier sur la chaîne YouTube commune avec le titre `MAATI_Yacine`, puis épingler un
   commentaire contenant le lien du dépôt GitHub.
3. Copier la vidéo dans le dépôt (`video/MAATI_Yacine.mp4`). GitHub refuse les fichiers de plus
   de 100 Mo : compresser la vidéo (par exemple
   `ffmpeg -i in.mp4 -vcodec libx264 -crf 28 -preset slow -acodec aac MAATI_Yacine.mp4`), ou
   utiliser Git LFS (`git lfs track "*.mp4"`), ou la joindre à une *Release* GitHub.
