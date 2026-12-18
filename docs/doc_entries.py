"""
Contents of the PDF documentation (in French): one entry per public class,
method and function, with a minimal example that ``build_documentation.py``
executes to capture its real output.

Each section is ``(title, introduction, entries)``; each entry is
``(key, description, example)`` where ``key`` is ``Class.method``,
``Class`` or ``module:function``.
"""

PRELUDE = '''\
from automata_extensions.fa import ExtendedDFA, ExtendedNFA

# d : mots sur {a, b} dont le nombre de a est multiple de 3
d = ExtendedDFA(
    states={"0", "1", "2"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"},
                 "1": {"a": "2", "b": "1"},
                 "2": {"a": "0", "b": "2"}},
    initial_state="0", final_states={"0"},
)

# n : NFA avec une epsilon-transition (écrite "")
n = ExtendedNFA(
    states={"p", "q", "r"}, input_symbols={"a", "b"},
    transitions={"p": {"a": {"p", "q"}, "": {"r"}},
                 "q": {"b": {"q"}},
                 "r": {"a": {"r"}}},
    initial_state="p", final_states={"q", "r"},
)
'''

SECTIONS = [
    # ------------------------------------------------------------------ #
    ("Les classes d'automates",
     "Les trois classes étendues héritent à la fois de <code>ExtendedFA</code> (qui regroupe "
     "tous les mixins) et de la classe correspondante d'automata-lib. Elles se construisent "
     "exactement comme les classes d'origine, dont toutes les méthodes restent disponibles.",
     [
         ("ExtendedFA",
          "Classe abstraite commune : <code>ExtendedFA(&lt;mixins...&gt;, FA)</code>. Elle n'est "
          "jamais instanciée directement ; elle porte les ~95 % des algorithmes, écrits une seule "
          "fois pour tous les types d'automates.",
          "from automata_extensions.fa import ExtendedFA, ExtendedDFA\n"
          "issubclass(ExtendedDFA, ExtendedFA)"),
         ("ExtendedDFA",
          "Automate fini déterministe (éventuellement partiel avec <code>allow_partial=True</code>).",
          "d.accepts('aaab'), type(d).__mro__[1].__name__"),
         ("ExtendedDFA.from_regex",
          "DFA (minimal par défaut, états renommés q0, q1...) d'une expression régulière.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA.from_regex('(a|b)*abb')\n"
          "len(a.states), a.accepts('babb')"),
         ("ExtendedNFA",
          "Automate fini non déterministe ; les ε-transitions sont étiquetées par la chaîne vide.",
          "n.accepts('aab'), n.is_deterministic()"),
         ("ExtendedNFA.from_regex_thompson",
          "NFA d'une expression régulière par notre implémentation de la construction de Thompson "
          "(item 51).",
          "from automata_extensions.fa import ExtendedNFA\n"
          "t = ExtendedNFA.from_regex_thompson('a*b')\n"
          "len(t.states), t.accepts('aab')"),
         ("ExtendedNFA.from_grammar",
          "NFA d'une grammaire régulière (ou fortement régulière), donnée comme objet ou comme texte.",
          "from automata_extensions.fa import ExtendedNFA\n"
          "ExtendedNFA.from_grammar('S -> aS | b').accepts('aab')"),
         ("ExtendedNFA.from_grammar_string",
          "Comme <code>from_grammar</code>, à partir du texte de la grammaire (notation compacte acceptée).",
          "from automata_extensions.fa import ExtendedNFA\n"
          "a = ExtendedNFA.from_grammar_string('S -> abS | bcS | bbS | a | b')\n"
          "a.accepts('bcbba'), a.accepts('bcbbc')"),
         ("ExtendedGNFA",
          "Automate généralisé (transitions étiquetées par des expressions régulières), utilisé "
          "pour l'élimination d'états d'automata-lib.",
          "g = d.to_gnfa()\n"
          "type(g).__name__, len(g.states)"),
     ]),
    # ------------------------------------------------------------------ #
    ("CoreMixin : vue normalisée des transitions",
     "Le socle de tous les mixins : une vue unique <code>δ(p, a) = ensemble d'états</code> "
     "pour les DFA, NFA et GNFA, et des constructeurs d'automates.",
     [
         ("CoreMixin",
          "Mixin (sans __init__ ni état) : Fondations communes : vue normalisée δ(p, a), constructeurs d'automates, ε-fermeture.",
          "from automata_extensions.fa.mixins import CoreMixin\n"
          "issubclass(ExtendedDFA, CoreMixin), issubclass(ExtendedNFA, CoreMixin)"),
         ("CoreMixin.input_parameters",
          "Paramètres du constructeur, collectés le long de tout le MRO (corrige le problème des "
          "<code>__slots__</code> des mixins) ; permet <code>copy()</code>.",
          "sorted(d.input_parameters)"),
         ("CoreMixin.epsilon_closure",
          "ε-fermeture d'un état ou d'un ensemble d'états (item 34). Complexité O(|Q| + |E|).",
          "sorted(n.epsilon_closure('p')), sorted(n.epsilon_closure({'q', 'p'}))"),
     ]),
    # ------------------------------------------------------------------ #
    ("TraversalMixin : parcours (items 1, 2, 17, 18)",
     "Parcours du graphe de transitions, indépendamment des symboles.",
     [
         ("TraversalMixin",
          "Mixin (sans __init__ ni état) : Parcours en profondeur et en largeur, voisinages.",
          "from automata_extensions.fa.mixins import TraversalMixin\n"
          "issubclass(ExtendedDFA, TraversalMixin), issubclass(ExtendedNFA, TraversalMixin)"),
         ("TraversalMixin.successor_states",
          "Successeurs directs d'un état (toutes lettres confondues).",
          "sorted(d.successor_states('1'))"),
         ("TraversalMixin.predecessor_states",
          "Prédécesseurs directs d'un état ; avec <code>transitive=True</code>, tous les états "
          "qui peuvent l'atteindre (item 18).",
          "sorted(n.predecessor_states('q')), sorted(n.predecessor_states('q', transitive=True))"),
         ("TraversalMixin.dfs",
          "Parcours en profondeur (ordre préfixe), itératif par défaut ou récursif (item 1).",
          "d.dfs(), d.dfs(recursive=True)"),
         ("TraversalMixin.bfs",
          "Parcours en largeur depuis l'état initial ou un état donné (item 2).",
          "n.bfs(), n.bfs('q')"),
         ("TraversalMixin.bfs_levels",
          "Distance (nombre de transitions) de chaque état atteignable.",
          "n.bfs_levels()"),
         ("TraversalMixin.reachable_states",
          "États atteignables depuis un état donné (item 17).",
          "sorted(n.reachable_states('r'))"),
     ]),
    # ------------------------------------------------------------------ #
    ("AccessibilityMixin : accessibilité et émondage (items 3 à 9, 19)",
     "Un état est accessible s'il est atteignable depuis l'état initial, co-accessible s'il "
     "peut atteindre un état final, utile s'il est les deux. Émonder, c'est ne garder que les "
     "états utiles.",
     [
         ("AccessibilityMixin",
          "Mixin (sans __init__ ni état) : Accessibilité, co-accessibilité, émondage, sous-automate induit.",
          "from automata_extensions.fa.mixins import AccessibilityMixin\n"
          "issubclass(ExtendedDFA, AccessibilityMixin), issubclass(ExtendedNFA, AccessibilityMixin)"),
         ("AccessibilityMixin.accessible_states", "États accessibles (item 3).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA(states={0, 1, 2}, input_symbols={'a'},\n"
          "    transitions={0: {'a': 0}, 1: {'a': 2}, 2: {'a': 2}},\n"
          "    initial_state=0, final_states={0, 2})\n"
          "sorted(a.accessible_states())"),
         ("AccessibilityMixin.is_accessible", "Teste si un état est accessible (item 4).",
          "d.is_accessible('2')"),
         ("AccessibilityMixin.coaccessible_states", "États co-accessibles (item 5).",
          "sorted(n.coaccessible_states())"),
         ("AccessibilityMixin.is_coaccessible", "Teste si un état est co-accessible (item 6).",
          "n.is_coaccessible('r')"),
         ("AccessibilityMixin.useful_states", "États utiles = accessibles et co-accessibles (item 7).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA.from_regex('ab').complete()\n"
          "sorted(a.states), sorted(a.useful_states())"),
         ("AccessibilityMixin.is_trim", "Vrai si tous les états sont utiles (item 9).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('ab').complete().is_trim()"),
         ("AccessibilityMixin.trim",
          "Automate émondé (item 8) ; pour un langage vide, l'état initial seul.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "t = ExtendedDFA.from_regex('ab').complete().trim()\n"
          "sorted(t.states), t.is_trim()"),
         ("AccessibilityMixin.induced_subautomaton",
          "Sous-automate induit par un ensemble d'états contenant l'état initial (item 19).",
          "s = d.induced_subautomaton({'0', '1'})\n"
          "sorted(s.states), s.accepts('bb'), s.accepts('a')"),
     ]),
    # ------------------------------------------------------------------ #
    ("SCCMixin : composantes fortement connexes, cycles, vide, infini (items 10 à 14)",
     "Tarjan et Kosaraju en version itérative ; la finitude se ramène à l'absence de cycle "
     "dans la partie utile.",
     [
         ("SCCMixin",
          "Mixin (sans __init__ ni état) : Composantes fortement connexes, cycles, vide et finitude du langage.",
          "from automata_extensions.fa.mixins import SCCMixin\n"
          "issubclass(ExtendedDFA, SCCMixin), issubclass(ExtendedNFA, SCCMixin)"),
         ("SCCMixin.strongly_connected_components",
          "Composantes fortement connexes, par Tarjan (défaut) ou Kosaraju. O(|Q| + |E|).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={'a', 'b'},\n"
          "    transitions={0: {'a': 1}, 1: {'a': 0, 'b': 2}, 2: {'a': 3}, 3: {'a': 2}},\n"
          "    initial_state=0, final_states={3}, allow_partial=True)\n"
          "[sorted(c) for c in a.strongly_connected_components('kosaraju')]"),
         ("SCCMixin.is_strongly_connected", "Vrai s'il n'y a qu'une composante.",
          "d.is_strongly_connected(), n.is_strongly_connected()"),
         ("SCCMixin.has_cycle", "Existence d'un cycle (item 11).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "d.has_cycle(), ExtendedDFA.from_regex('ab').trim().has_cycle()"),
         ("SCCMixin.has_cycle_from", "Existence d'un cycle atteignable depuis un état (item 12).",
          "n.has_cycle_from('q')"),
         ("SCCMixin.find_cycle", "Un cycle (liste d'états, premier = dernier) ou None.",
          "d.find_cycle('1')"),
         ("SCCMixin.is_empty", "Langage vide : aucun état final accessible (item 13).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA(states={0, 1}, input_symbols={'a'},\n"
          "    transitions={0: {'a': 0}, 1: {'a': 1}}, initial_state=0, final_states={1})\n"
          "a.is_empty(), d.is_empty()"),
         ("SCCMixin.is_infinite", "Langage infini : cycle dans la partie utile (item 14).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "d.is_infinite(), ExtendedDFA.from_regex('ab|b').is_infinite()"),
         ("SCCMixin.is_finite", "Négation de <code>is_infinite</code>.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('a(b|c)').is_finite()"),
     ]),
    # ------------------------------------------------------------------ #
    ("SimulationMixin : reconnaissance et traces (items 15, 16)",
     "Simulation par ensembles d'états (avec ε-fermeture), traces lisibles.",
     [
         ("SimulationMixin",
          "Mixin (sans __init__ ni état) : Reconnaissance de mots et traces d'exécution.",
          "from automata_extensions.fa.mixins import SimulationMixin\n"
          "issubclass(ExtendedDFA, SimulationMixin), issubclass(ExtendedNFA, SimulationMixin)"),
         ("SimulationMixin.accepts", "Le mot est-il reconnu ? (False si un symbole est inconnu).",
          "d.accepts('abab'), d.accepts('aaa'), n.accepts('ba')"),
         ("SimulationMixin.run",
          "Exécution complète : objet <code>RunTrace</code> affichable "
          "(<code>q0 → q1 → ... → accept</code>). ValueError si un symbole est inconnu.",
          "print(d.run('abaa'))"),
         ("SimulationMixin.trace", "Liste des transitions (état, symbole, état) de l'exécution.",
          "d.trace('ab')"),
         ("RunTrace", "Résultat de <code>run</code> : mot, étapes, acceptation.",
          "r = n.run('ab')\nr.accepted, r.deterministic, len(r.steps)"),
         ("RunTrace.path", "Suite des états (ou ensembles d'états) parcourus.",
          "d.run('ab').path"),
         ("RunTrace.table", "Tableau étape / symbole lu / état(s).",
          "print(d.run('ab').table())"),
         ("RunStep", "Une étape : symbole lu (None au départ) et ensemble d'états actifs.",
          "d.run('a').steps[1]"),
     ]),
    # ------------------------------------------------------------------ #
    ("TransformationMixin : déterminisme, complétion, complémentaire (items 20 à 22, 33 à 38)",
     "Transformations classiques ; chacune renvoie un nouvel automate.",
     [
         ("TransformationMixin",
          "Mixin (sans __init__ ni état) : Déterminisation, complétion, complémentaire, miroir, suppression des ε.",
          "from automata_extensions.fa.mixins import TransformationMixin\n"
          "issubclass(ExtendedDFA, TransformationMixin), issubclass(ExtendedNFA, TransformationMixin)"),
         ("TransformationMixin.is_deterministic",
          "Pas d'ε-transition et au plus un successeur par état et par lettre (item 33).",
          "d.is_deterministic(), n.is_deterministic()"),
         ("TransformationMixin.determinize",
          "Construction des sous-ensembles (avec ε-fermeture) ; états = frozensets (item 35).",
          "a = n.determinize()\n"
          "sorted(map(sorted, a.states))"),
         ("TransformationMixin.to_dfa", "Alias de <code>determinize</code> (item 52).",
          "len(n.to_dfa().states)"),
         ("TransformationMixin.to_nfa", "Le même automate vu comme NFA.",
          "type(d.to_nfa()).__name__"),
         ("TransformationMixin.remove_epsilon_transitions",
          "Suppression des ε-transitions : δ'(q, a) = C(δ(C(q), a)) (item 37).",
          "m = n.remove_epsilon_transitions()\n"
          "sorted((p, a, q) for p, q, a in m.iter_transitions())"),
         ("TransformationMixin.is_complete", "Chaque état a une transition par lettre (item 20).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "d.is_complete(), ExtendedDFA.from_regex('ab').is_complete()"),
         ("TransformationMixin.complete", "Complétion par un état puits (« ⊥ » par défaut) (item 21).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "sorted(ExtendedDFA.from_regex('ab').complete().states)"),
         ("TransformationMixin.complement",
          "Complémentaire : déterminiser, compléter, échanger finaux et non finaux (item 22).",
          "c = d.complement()\nc.accepts('a'), c.accepts('aaa')"),
         ("TransformationMixin.is_universal", "Langage égal à Σ* (item 38).",
          "d.is_universal(), d.product(d.complement(), 'union').is_universal()"),
         ("TransformationMixin.reverse", "Automate (NFA) du langage miroir (item 36).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "r = ExtendedDFA.from_regex('ab*').reverse()\n"
          "r.accepts('bba'), r.accepts('abb')"),
         ("TransformationMixin.rename_states",
          "Renommage des états (q0, q1... en ordre BFS, ou dictionnaire partiel).",
          "sorted(n.determinize().rename_states().states)"),
     ]),
    # ------------------------------------------------------------------ #
    ("RelationsMixin : produit, inclusion, égalité, isomorphisme (items 23 à 26)",
     "Le produit est construit paresseusement (seules les paires accessibles), sur la réunion "
     "des alphabets, un état absent jouant le rôle de puits.",
     [
         ("RelationsMixin",
          "Mixin (sans __init__ ni état) : Produit paresseux et relations entre langages et automates.",
          "from automata_extensions.fa.mixins import RelationsMixin\n"
          "issubclass(ExtendedDFA, RelationsMixin), issubclass(ExtendedNFA, RelationsMixin)"),
         ("RelationsMixin.product",
          "Produit de deux automates ; <code>operation</code> = intersection, union, difference, "
          "symmetric_difference ou fonction ; <code>is_final(p, q)</code> en option.",
          "p = d.product(n, 'intersection')\n"
          "p.accepts('aaa'), p.accepts('b')"),
         ("RelationsMixin.distinguishing_word",
          "Mot le plus court accepté par un seul des deux automates (contre-exemple), ou None.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('a*').distinguishing_word(ExtendedDFA.from_regex('a*|b'))"),
         ("RelationsMixin.language_subset", "Inclusion L(A) ⊆ L(B) (item 24).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('ab').language_subset(ExtendedDFA.from_regex('a*b*'))"),
         ("RelationsMixin.language_superset", "Inclusion L(A) ⊇ L(B).",
          "d.language_superset(d.minimize())"),
         ("RelationsMixin.language_equals", "Égalité des langages par double inclusion (item 25).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('(a|b)*').language_equals(ExtendedDFA.from_regex('(a*b*)*'))"),
         ("RelationsMixin.is_equivalent", "Synonyme de <code>language_equals</code>.",
          "d.is_equivalent(d.brzozowski_minimize())"),
         ("RelationsMixin.language_disjoint", "Intersection vide.",
          "d.language_disjoint(d.complement())"),
         ("RelationsMixin.find_isomorphism",
          "Bijection entre états préservant structure, initial et finaux, ou None (item 26).",
          "d.find_isomorphism(d.rename_states({'0': 'x', '1': 'y', '2': 'z'}))"),
         ("RelationsMixin.is_isomorphic", "Existence d'un isomorphisme.",
          "d.is_isomorphic(d.rename_states(prefix='s'))"),
         ("automata_extensions.fa.mixins.relations:other_as_extended",
          "Convertit un automate d'automata-lib en automate étendu (sans effet s'il l'est déjà).",
          "from automata.fa.dfa import DFA\n"
          "from automata_extensions.fa.mixins.relations import other_as_extended\n"
          "plain = DFA(states={0}, input_symbols={'a'}, transitions={0: {'a': 0}},\n"
          "            initial_state=0, final_states={0})\n"
          "type(other_as_extended(plain)).__name__"),
     ]),
    # ------------------------------------------------------------------ #
    ("MinimizationMixin : distinguabilité et minimisation (items 29 à 32)",
     "Algorithme des paires (remplissage de table) et raffinement de Moore ; minimisation de "
     "Brzozowski.",
     [
         ("MinimizationMixin",
          "Mixin (sans __init__ ni état) : États distinguables, classes d'équivalence, minimisation.",
          "from automata_extensions.fa.mixins import MinimizationMixin\n"
          "issubclass(ExtendedDFA, MinimizationMixin), issubclass(ExtendedNFA, MinimizationMixin)"),
         ("MinimizationMixin.distinguishable_pairs",
          "Paires d'états distinguables, avec l'étape où elles sont séparées (item 29).",
          "sorted((sorted(p), k) for p, k in d.distinguishable_pairs().items())"),
         ("MinimizationMixin.distinguishable_states", "Ensemble des paires distinguables.",
          "len(d.distinguishable_states())"),
         ("MinimizationMixin.pair_table", "Table triangulaire des paires (« = » : équivalentes).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={'a'},\n"
          "    transitions={0: {'a': 1}, 1: {'a': 2}, 2: {'a': 3}, 3: {'a': 0}},\n"
          "    initial_state=0, final_states={0, 2})\n"
          "print(a.pair_table())"),
         ("MinimizationMixin.refinement_steps", "Partitions successives de Moore.",
          "[[sorted(c) for c in step] for step in d.refinement_steps()]"),
         ("MinimizationMixin.equivalence_classes",
          "Classes d'états indistinguables (Myhill–Nerode sur les états, item 30).",
          "d.equivalence_classes()"),
         ("MinimizationMixin.is_minimal", "Déterministe, accessible, classes singletons (item 31).",
          "d.is_minimal(), n.is_minimal()"),
         ("MinimizationMixin.minimize",
          "DFA minimal (item 32) ; <code>keep_original_names=True</code> nomme chaque classe par un "
          "représentant. Complet si l'entrée l'est, partiel sinon.",
          "sorted(n.minimize(keep_original_names=True).states, key=str)"),
         ("MinimizationMixin.brzozowski_minimize", "Minimisation par det(rev(det(rev(A)))).",
          "d.brzozowski_minimize().is_isomorphic(d.minimize())"),
     ]),
    # ------------------------------------------------------------------ #
    ("LanguageOperationsMixin : opérations régulières (items 27, 28, 42 à 48)",
     "Constructions par ε-transitions ; noms choisis pour ne pas masquer les méthodes "
     "d'automata-lib de même nom mais de sens différent.",
     [
         ("LanguageOperationsMixin",
          "Mixin (sans __init__ ni état) : Opérations régulières, quotients, clôture par préfixe.",
          "from automata_extensions.fa.mixins import LanguageOperationsMixin\n"
          "issubclass(ExtendedDFA, LanguageOperationsMixin), issubclass(ExtendedNFA, LanguageOperationsMixin)"),
         ("LanguageOperationsMixin.epsilon_union", "Union par un nouvel état initial et des ε-transitions.",
          "u = d.epsilon_union(n)\nu.accepts('aaa'), u.accepts('ab')"),
         ("LanguageOperationsMixin.concatenation", "Concaténation L·M (item 45).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "c = ExtendedDFA.from_regex('a').concatenation(ExtendedDFA.from_regex('b*'))\n"
          "c.accepts('abb'), c.accepts('b')"),
         ("LanguageOperationsMixin.star", "Étoile de Kleene L* (item 46).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "s = ExtendedDFA.from_regex('ab').star()\n"
          "s.accepts(''), s.accepts('abab'), s.accepts('aba')"),
         ("LanguageOperationsMixin.left_quotient_word", "Quotient à gauche u⁻¹L = {w | uw ∈ L} (item 47).",
          "q = d.left_quotient_word('a')\nq.accepts('aa'), q.accepts('')"),
         ("LanguageOperationsMixin.right_quotient_word", "Quotient à droite L·u⁻¹ = {w | wu ∈ L} (item 48).",
          "q = d.right_quotient_word('a')\nq.accepts('aa'), q.accepts('')"),
         ("LanguageOperationsMixin.is_prefix_closed", "Tout préfixe d'un mot du langage est dans le langage (item 27).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('a*b?').is_prefix_closed(), d.is_prefix_closed()"),
         ("LanguageOperationsMixin.prefix_closed_sublanguage",
          "Plus grand sous-langage préfixe-clos (item 28).",
          "p = d.prefix_closed_sublanguage()\np.accepts('bbb'), p.accepts('aaa')"),
     ]),
    # ------------------------------------------------------------------ #
    ("ConversionsMixin : automate → expression régulière (items 39, 53, 54)",
     "Élimination d'états sur un ε-NFA normalisé, et résolution du système d'équations par le "
     "lemme d'Arden.",
     [
         ("ConversionsMixin",
          "Mixin (sans __init__ ni état) : Conversions automate → expression régulière.",
          "from automata_extensions.fa.mixins import ConversionsMixin\n"
          "issubclass(ExtendedDFA, ConversionsMixin), issubclass(ExtendedNFA, ConversionsMixin)"),
         ("ConversionsMixin.to_gnfa", "GNFA d'automata-lib (classe étendue).",
          "type(n.to_gnfa()).__name__"),
         ("ConversionsMixin.to_regex", "Expression régulière par le GNFA d'automata-lib.",
          "d.to_regex()"),
         ("ConversionsMixin.normalize",
          "ε-NFA normalisé : nouvel état initial I sans arc entrant, unique état final F sans arc sortant.",
          "g = d.normalize()\ng.initial_state, sorted(g.final_states)"),
         ("ConversionsMixin.to_regex_elimination",
          "Expression par élimination d'états, dans l'ordre donné (item 53).",
          "d.to_regex_elimination(['2', '1', '0'])"),
         ("ConversionsMixin.elimination_steps", "Journal lisible de chaque élimination.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "print(ExtendedDFA.from_regex('ab*').elimination_steps())"),
         ("ConversionsMixin.to_regex_optimum",
          "Essaie plusieurs ordres d'élimination et garde l'expression simplifiée la plus courte.",
          "d.to_regex_optimum()"),
         ("ConversionsMixin.to_regex_arden_optimum", "Idem avec la méthode d'Arden.",
          "d.to_regex_arden_optimum()"),
         ("ConversionsMixin.best_regex", "Meilleure des deux méthodes précédentes.",
          "d.best_regex()"),
         ("ConversionsMixin.equations",
          "Système X_q = Σ a·X_r (+ ε si q final) de l'automate (item 58).",
          "print(d.equations())"),
         ("ConversionsMixin.to_regex_arden", "Expression par le lemme d'Arden (item 54).",
          "d.to_regex_arden()"),
         ("ConversionsMixin.arden_steps", "Journal de la résolution (Arden, substitutions).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "print(ExtendedDFA.from_regex('ab*').arden_steps())"),
     ]),
    # ------------------------------------------------------------------ #
    ("WordsMixin : mots, énumération, produit synchronisé",
     "Recherche des mots les plus courts sans déterminiser tout l'automate, énumération en "
     "ordre radiciel, chemin acceptant, composition parallèle.",
     [
         ("WordsMixin",
          "Mixin (sans __init__ ni état) : Mots les plus courts, énumération, chemins acceptants, produit synchronisé, alias.",
          "from automata_extensions.fa.mixins import WordsMixin\n"
          "issubclass(ExtendedDFA, WordsMixin), issubclass(ExtendedNFA, WordsMixin)"),
         ("WordsMixin.iter_shortest_words", "Itérateur des mots acceptés de longueur minimale.",
          "from automata_extensions.fa import ExtendedNFA\n"
          "a = ExtendedNFA.from_regex('(a|b)*(ab|ba)(a|b)*', input_symbols={'a', 'b'})\n"
          "list(a.iter_shortest_words())"),
         ("WordsMixin.shortest_words", "Liste des mots les plus courts (au plus <code>limit</code>).",
          "from automata_extensions.fa import ExtendedNFA\n"
          "ExtendedNFA.from_regex('(a|b)(a|b)', input_symbols={'a', 'b'}).shortest_words(limit=3)"),
         ("WordsMixin.shortest_word", "Plus petit mot accepté (ordre radiciel), ou None.",
          "d.complement().shortest_word()"),
         ("WordsMixin.iter_words", "Énumération du langage en ordre radiciel.",
          "from itertools import islice\nlist(islice(d.iter_words(), 6))"),
         ("WordsMixin.words", "Mots de longueur au plus k.",
          "n.words(2)"),
         ("WordsMixin.accepting_path", "Un chemin acceptant (transitions, ε comprises) ou None.",
          "n.accepting_path('ab')"),
         ("WordsMixin.execution_trace",
          "Trace (état, symbole, état) : exécution du DFA, ou chemin acceptant du NFA.",
          "d.execution_trace('aab')"),
         ("WordsMixin.synchronized_product",
          "Composition parallèle : lettres communes synchronisées, lettres propres entrelacées.",
          "from automata_extensions.fa import ExtendedNFA\n"
          "u = ExtendedNFA(states={0, 1, 2}, input_symbols={'p', 'r'},\n"
          "    transitions={0: {'p': {1}}, 1: {'r': {2}}}, initial_state=0, final_states={2})\n"
          "m = ExtendedNFA(states={0, 1, 2}, input_symbols={'p', 'c'},\n"
          "    transitions={0: {'p': {1}}, 1: {'c': {2}}}, initial_state=0, final_states={2})\n"
          "s = u.synchronized_product(m)\n"
          "sorted(w for w in ['prc', 'pcr', 'rpc', 'pr'] if s.accepts(w))"),
         ("WordsMixin.successors_graph", "Alias de <code>successor_states</code>.",
          "sorted(d.successors_graph('0'))"),
         ("WordsMixin.predecessors_graph", "Alias de <code>predecessor_states</code>.",
          "sorted(d.predecessors_graph('0'))"),
         ("WordsMixin.is_included_in", "Alias de <code>language_subset</code>.",
          "d.is_included_in(d)"),
         ("WordsMixin.is_isomorphic_to", "Alias de <code>is_isomorphic</code>.",
          "d.is_isomorphic_to(d.minimize(keep_original_names=True))"),
     ]),
    # ------------------------------------------------------------------ #
    ("GrammaireMixin : automate → grammaire (items 55, 56)",
     "Une transition p --a--> q donne p → a q ; un état final p donne p → ε.",
     [
         ("GrammaireMixin",
          "Mixin (sans __init__ ni état) : Conversions automate → grammaire et arbres de dérivation.",
          "from automata_extensions.fa.mixins import GrammaireMixin\n"
          "issubclass(ExtendedDFA, GrammaireMixin), issubclass(ExtendedNFA, GrammaireMixin)"),
         ("GrammaireMixin.to_grammar", "Grammaire linéaire droite équivalente (RegularGrammar).",
          "print(d.to_grammar())"),
         ("GrammaireMixin.to_left_grammar", "Grammaire linéaire gauche équivalente.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "print(ExtendedDFA.from_regex('ab*').to_left_grammar())"),
         ("GrammaireMixin.derivation_tree",
          "Arbre de dérivation d'un mot dans la grammaire de l'automate (None si rejeté).",
          "d.derivation_tree('aaa').sequence()"),
     ]),
    # ------------------------------------------------------------------ #
    ("AlgebraMixin : Myhill–Nerode, résiduels, morphismes, monoïdes (items 59 à 62)",
     "Côté algébrique des langages réguliers.",
     [
         ("AlgebraMixin",
          "Mixin (sans __init__ ni état) : Myhill–Nerode, résiduels, morphismes, monoïdes.",
          "from automata_extensions.fa.mixins import AlgebraMixin\n"
          "issubclass(ExtendedDFA, AlgebraMixin), issubclass(ExtendedNFA, AlgebraMixin)"),
         ("AlgebraMixin.myhill_nerode_partition",
          "Partition de Myhill–Nerode de Σ* (objet <code>MyhillNerodePartition</code>).",
          "print(d.myhill_nerode_partition())"),
         ("AlgebraMixin.myhill_nerode_classes", "Plus court représentant de chaque classe.",
          "d.myhill_nerode_classes()"),
         ("AlgebraMixin.myhill_nerode_index", "Nombre de classes (= états du DFA minimal complet).",
          "d.myhill_nerode_index()"),
         ("AlgebraMixin.residuals", "Résiduels distincts u⁻¹L (DFA), indexés par u.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "r = ExtendedDFA.from_regex('ab*').residuals()\n"
          "sorted(r), r['a'].accepts('bb')"),
         ("AlgebraMixin.residual_automaton",
          "Automate des résiduels : états q0, q1... ou nommés u⁻¹L (item 60).",
          "sorted(d.residual_automaton(names='words').states)"),
         ("AlgebraMixin.is_morphism_to", "Teste si une application d'états est un morphisme (item 61).",
          "d.is_morphism_to(d, {'0': '0', '1': '1', '2': '2'})"),
         ("AlgebraMixin.find_morphism_to", "Morphisme vers un automate déterministe (forcé), ou None.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "big = ExtendedDFA(states=set(range(6)), input_symbols={'a', 'b'},\n"
          "    transitions={i: {'a': (i + 1) % 6, 'b': i} for i in range(6)},\n"
          "    initial_state=0, final_states={0, 3})\n"
          "big.find_morphism_to(d)"),
         ("AlgebraMixin.quotient_by", "Fusion d'états selon une application (pas forcément une congruence).",
          "sorted(d.quotient_by({'0': '0', '1': '0', '2': '2'}).states)"),
         ("AlgebraMixin.project", "Image par un morphisme lettre à lettre (None efface la lettre).",
          "d.project({'a': 'x', 'b': None}).accepts('xxx')"),
         ("AlgebraMixin.inverse_project", "Image réciproque h⁻¹(L) par un morphisme lettre à lettre.",
          "d.inverse_project({'c': 'a'}).accepts('ccc')"),
         ("AlgebraMixin.transition_monoid", "Monoïde des transitions de l'automate.",
          "len(d.transition_monoid())"),
         ("AlgebraMixin.syntactic_monoid", "Monoïde syntaxique (du DFA minimal complet) (item 62).",
          "m = d.syntactic_monoid()\nlen(m), m.elements_words()"),
         ("AlgebraMixin.is_star_free", "Sans étoile ⇔ monoïde syntaxique apériodique (Schützenberger).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "d.is_star_free(), ExtendedDFA.from_regex('(ab)*').is_star_free()"),
         ("MyhillNerodeClass", "Une classe : représentant, état du DFA minimal, appartenance à L.",
          "d.myhill_nerode_partition().classes[1]"),
         ("MyhillNerodePartition", "Partition de Myhill–Nerode.",
          "len(d.myhill_nerode_partition())"),
         ("MyhillNerodePartition.index", "Nombre de classes.",
          "d.myhill_nerode_partition().index"),
         ("MyhillNerodePartition.class_of", "Classe d'un mot.",
          "str(d.myhill_nerode_partition().class_of('abab'))"),
         ("MyhillNerodePartition.equivalent", "u ≡ v ⇔ u⁻¹L = v⁻¹L.",
          "p = d.myhill_nerode_partition()\np.equivalent('ab', 'ba'), p.equivalent('a', 'aa')"),
         ("MyhillNerodePartition.separating_suffix", "Suffixe le plus court qui sépare deux mots.",
          "d.myhill_nerode_partition().separating_suffix('a', 'aa')"),
         ("MyhillNerodePartition.table", "Tableau des classes et de leurs successeurs.",
          "print(d.myhill_nerode_partition().table())"),
         ("TransitionMonoid", "Monoïde des transformations f_w : Q → Q induites par les mots.",
          "str(d.transition_monoid())"),
         ("TransitionMonoid.compose", "Produit f·g (f puis g) de deux transformations.",
          "m = d.syntactic_monoid()\nm.name(m.compose(m.element('a'), m.element('aa')))"),
         ("TransitionMonoid.element", "Transformation d'un mot (images des états).",
          "d.syntactic_monoid().element('a')"),
         ("TransitionMonoid.name", "Plus court mot d'un élément.",
          "m = d.syntactic_monoid()\nm.name(m.element('aaaa'))"),
         ("TransitionMonoid.multiply", "Produit de deux classes de mots.",
          "d.syntactic_monoid().multiply('aa', 'aa')"),
         ("TransitionMonoid.elements_words", "Les éléments, nommés par leur plus court mot.",
          "d.syntactic_monoid().elements_words()"),
         ("TransitionMonoid.idempotents", "Éléments e tels que e·e = e.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "ExtendedDFA.from_regex('(ab)*').syntactic_monoid().idempotents()"),
         ("TransitionMonoid.is_commutative", "f·g = g·f pour tous f, g.",
          "d.syntactic_monoid().is_commutative()"),
         ("TransitionMonoid.is_aperiodic", "f^n = f^(n+1) pour tout f (langage sans étoile).",
          "d.syntactic_monoid().is_aperiodic()"),
         ("TransitionMonoid.is_group", "Tous les éléments sont des permutations.",
          "d.syntactic_monoid().is_group()"),
         ("TransitionMonoid.relations", "Relations ua = v trouvées pendant le parcours.",
          "d.syntactic_monoid().relations()"),
         ("TransitionMonoid.cayley_table", "Table de multiplication.",
          "print(d.syntactic_monoid().cayley_table())"),
         ("TransitionMonoid.transformations_table", "Chaque élément comme liste d'images.",
          "print(d.syntactic_monoid().transformations_table())"),
         ("TransitionMonoid.accepting_elements", "Éléments f tels que f(q0) ∈ F (L = φ⁻¹(P)).",
          "d.syntactic_monoid().accepting_elements()"),
         ("SyntacticMonoid", "Monoïde des transitions du DFA minimal complet d'un langage.",
          "type(d.syntactic_monoid()).__name__"),
     ]),
    # ------------------------------------------------------------------ #
    ("VisualisationMixin et AnimationMixin : exports (items 40, 41)",
     "DOT et TikZ sont produits en Python pur ; SVG/PNG/PDF utilisent Graphviz.",
     [
         ("AnimationMixin",
          "Mixin (sans __init__ ni état) : Animation HTML interactive de la lecture d'un mot.",
          "from automata_extensions.fa.mixins import AnimationMixin\n"
          "issubclass(ExtendedDFA, AnimationMixin), issubclass(ExtendedNFA, AnimationMixin)"),
         ("VisualisationMixin",
          "Mixin (sans __init__ ni état) : Exports DOT, SVG, PNG, PDF, TikZ et LaTeX.",
          "from automata_extensions.fa.mixins import VisualisationMixin\n"
          "issubclass(ExtendedDFA, VisualisationMixin), issubclass(ExtendedNFA, VisualisationMixin)"),
         ("automata_extensions.fa.mixins.visualisation:ensure_graphviz",
          "Ajoute le dossier de Graphviz au PATH sous Windows si nécessaire ; True si <code>dot</code> est trouvé.",
          "from automata_extensions.fa.mixins.visualisation import ensure_graphviz\n"
          "ensure_graphviz()"),
         ("VisualisationMixin.dot", "Description Graphviz DOT (états et arcs à mettre en évidence en option).",
          "from automata_extensions.fa import ExtendedDFA\n"
          "print(ExtendedDFA.from_regex('ab').dot())"),
         ("VisualisationMixin.graph", "Objet <code>graphviz.Source</code> (affichage dans Jupyter).",
          "type(d.graph()).__name__"),
         ("VisualisationMixin.svg", "Dessin SVG (écrit dans un fichier si un chemin est donné).",
          "d.svg()[:38]"),
         ("VisualisationMixin.png", "Image PNG (octets).",
          "d.png()[:4]"),
         ("VisualisationMixin.pdf", "Document PDF (octets).",
          "d.pdf()[:4]"),
         ("VisualisationMixin.display", "Affiche l'automate dans un notebook (SVG).",
          "type(d.display()).__name__"),
         ("VisualisationMixin.tikz", "Code TikZ (bibliothèque automata) à inclure dans LaTeX.",
          "from automata_extensions.fa import ExtendedDFA\n"
          "print(ExtendedDFA.from_regex('ab').tikz())"),
         ("VisualisationMixin.latex", "Document LaTeX autonome contenant le dessin TikZ.",
          "d.latex().splitlines()[0]"),
         ("AnimationMixin.animate",
          "Page HTML autonome animant la lecture d'un mot (boutons, flèches du clavier).",
          "html = d.animate('aba')\nhtml[:15], len(html) > 1000"),
         ("AnimationMixin.animate_in_notebook", "Même animation, affichée dans Jupyter (iframe).",
          "type(d.animate_in_notebook('ab')).__name__"),
     ]),
    # ------------------------------------------------------------------ #
    ("Expressions régulières : l'arbre syntaxique (module regex)",
     "Une expression est un arbre immuable (<code>EmptySet</code>, <code>Epsilon</code>, "
     "<code>Symbol</code>, <code>Union</code>, <code>Concat</code>, <code>Star</code>). "
     "<code>str()</code> utilise la syntaxe d'automata-lib, <code>pretty()</code> la notation du cours.",
     [
         ("automata_extensions.regex.parser:parse_regex", "Analyse une expression (syntaxe d'automata-lib, ε, ∅).",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('a(b|c)*')"),
         ("RegexSyntaxError", "Erreur de syntaxe d'une expression (sous-classe de ValueError).",
          "from automata_extensions.regex import parse_regex, RegexSyntaxError\n"
          "try:\n    parse_regex('(a')\nexcept RegexSyntaxError as e:\n    print('erreur :', e)"),
         ("Regex", "Classe de base des expressions ; opérateurs <code>|</code> (union) et <code>+</code> (concaténation).",
          "from automata_extensions.regex import symbol\n"
          "str((symbol('a') | symbol('b')) + symbol('c'))"),
         ("Regex.nullable", "ε ∈ L(r) ?",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('a*b?').nullable(), parse_regex('a+').nullable()"),
         ("Regex.symbols", "Lettres utilisées.",
          "from automata_extensions.regex import parse_regex\n"
          "sorted(parse_regex('(a|b)*c').symbols())"),
         ("Regex.size", "Nombre de nœuds de l'arbre.",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(a|b)*c').size()"),
         ("Regex.is_empty_language", "L(r) = ∅ ?",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('a∅').is_empty_language()"),
         ("Regex.pretty", "Notation du cours (ε, ∅).",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('a|()').pretty()"),
         ("Regex.tree", "Dessin ASCII de l'arbre.",
          "from automata_extensions.regex import parse_regex\n"
          "print(parse_regex('a(b|c)*').tree())"),
         ("Regex.simplify", "Simplification jusqu'au point fixe (r|r*→r*, ε|rr*→r*...).",
          "from automata_extensions.regex import parse_regex\n"
          "str(parse_regex('(a*)*|()|aa*').simplify())"),
         ("Regex.derivative", "Dérivée de Brzozowski par une lettre (item 49).",
          "from automata_extensions.regex import parse_regex\n"
          "str(parse_regex('ab|ac*').derivative('a'))"),
         ("Regex.derivative_word", "Dérivée par un mot.",
          "from automata_extensions.regex import parse_regex\n"
          "str(parse_regex('(ab)*c').derivative_word('ab'))"),
         ("Regex.accepts", "w ∈ L(r) ⇔ ε ∈ L(dérivée de r par w).",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(ab)*').accepts('abab')"),
         ("Regex.positions", "Analyse des positions (objet <code>PositionAnalysis</code>).",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(a|b)*a').positions().firstpos"),
         ("Regex.firstpos", "Positions pouvant commencer un mot.",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(a|b)*a').firstpos()"),
         ("Regex.lastpos", "Positions pouvant terminer un mot.",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(a|b)*a').lastpos()"),
         ("Regex.followpos", "Positions pouvant suivre chaque position.",
          "from automata_extensions.regex import parse_regex\n"
          "parse_regex('(a|b)*a').followpos()"),
         ("Regex.to_nfa", "NFA de Thompson.",
          "from automata_extensions.regex import parse_regex\n"
          "len(parse_regex('ab').to_nfa().states)"),
         ("Regex.to_glushkov_nfa", "NFA des positions (Glushkov), sans ε-transition.",
          "from automata_extensions.regex import parse_regex\n"
          "len(parse_regex('(a|b)*a').to_glushkov_nfa().states)"),
         ("Regex.to_dfa", "DFA par les dérivées (défaut) ou par followpos (<code>method='positions'</code>).",
          "from automata_extensions.regex import parse_regex\n"
          "r = parse_regex('(a|b)*abb')\n"
          "len(r.to_dfa().states), len(r.to_dfa(method='positions').states)"),
         ("Regex.star", "Étoile (constructeur intelligent).",
          "from automata_extensions.regex import symbol\n"
          "str(symbol('a').star().star())"),
         ("Regex.reverse", "Expression du langage miroir.",
          "from automata_extensions.regex import parse_regex\n"
          "str(parse_regex('ab*c').reverse())"),
         ("EmptySet", "Langage vide ∅ (constante EMPTY).",
          "from automata_extensions.regex import EMPTY\nEMPTY.pretty(), EMPTY.nullable()"),
         ("Epsilon", "Mot vide ε (constante EPS).",
          "from automata_extensions.regex import EPS\nstr(EPS), EPS.pretty()"),
         ("Symbol", "Une lettre.",
          "from automata_extensions.regex import Symbol\nSymbol('a').accepts('a')"),
         ("Union", "Union (aplatie, sans doublon, triée).",
          "from automata_extensions.regex import parse_regex\nparse_regex('b|a|b').items"),
         ("Concat", "Concaténation (aplatie).",
          "from automata_extensions.regex import parse_regex\nlen(parse_regex('abc').items)"),
         ("Star", "Étoile de Kleene.",
          "from automata_extensions.regex import parse_regex\nparse_regex('(ab)*').inner"),
         ("automata_extensions.regex.ast:union", "Union intelligente (∅ neutre, doublons supprimés).",
          "from automata_extensions.regex import union, symbol, EMPTY\n"
          "str(union(symbol('b'), EMPTY, symbol('a'), symbol('b')))"),
         ("automata_extensions.regex.ast:concat", "Concaténation intelligente (ε neutre, ∅ absorbant).",
          "from automata_extensions.regex import concat, symbol, EPS\n"
          "str(concat(symbol('a'), EPS, symbol('b')))"),
         ("automata_extensions.regex.ast:star", "Étoile intelligente (∅* = ε* = ε, r** = r*).",
          "from automata_extensions.regex import star, EMPTY\nstr(star(EMPTY))"),
         ("automata_extensions.regex.ast:symbol", "Expression d'une lettre.",
          "from automata_extensions.regex import symbol\nsymbol('a')"),
         ("automata_extensions.regex.ast:reverse", "Fonction miroir.",
          "from automata_extensions.regex import parse_regex, reverse\n"
          "str(reverse(parse_regex('ab(c|de)*')))"),
         ("automata_extensions.regex.simplify:simplify", "Simplification (fonction).",
          "from automata_extensions.regex import simplify, parse_regex\n"
          "str(simplify(parse_regex('()|aa*')))"),
         ("automata_extensions.regex.derivatives:derivative", "Dérivée (fonction).",
          "from automata_extensions.regex import derivative, parse_regex\n"
          "str(derivative(parse_regex('a*b'), 'a'))"),
         ("automata_extensions.regex.derivatives:brzozowski_dfa",
          "Automate de Brzozowski : états = dérivées distinctes (item 50).",
          "from automata_extensions.regex import brzozowski_dfa, parse_regex\n"
          "sorted(brzozowski_dfa(parse_regex('(ab)*'), {'a', 'b'}).states)"),
         ("automata_extensions.regex.thompson:thompson", "Construction de Thompson (item 51).",
          "from automata_extensions.regex import thompson\n"
          "t = thompson('a|b')\nlen(t.states), t.accepts('b')"),
         ("PositionAnalysis", "nullable, firstpos, lastpos et followpos d'une expression marquée.",
          "from automata_extensions.regex import PositionAnalysis, parse_regex\n"
          "p = PositionAnalysis(parse_regex('(a|b)*abb'))\n"
          "sorted(p.firstpos), sorted(p.followpos[3])"),
         ("PositionAnalysis.table", "Table des positions (symbole et followpos).",
          "from automata_extensions.regex import PositionAnalysis, parse_regex\n"
          "print(PositionAnalysis(parse_regex('(a|b)*a')).table())"),
         ("PositionAnalysis.to_glushkov_nfa", "Automate de Glushkov.",
          "from automata_extensions.regex import PositionAnalysis, parse_regex\n"
          "PositionAnalysis(parse_regex('ab')).to_glushkov_nfa().accepts('ab')"),
         ("PositionAnalysis.to_dfa", "DFA d'Aho–Sethi–Ullman (marqueur de fin #).",
          "from automata_extensions.regex import PositionAnalysis, parse_regex\n"
          "len(PositionAnalysis(parse_regex('(a|b)*abb')).to_dfa().states)"),
     ]),
    # ------------------------------------------------------------------ #
    ("Équations de langages et lemme d'Arden (items 57, 58)",
     "Lemme d'Arden : si ε ∉ A, l'équation X = A·X + B a pour unique solution X = A*·B.",
     [
         ("automata_extensions.equations.arden:arden", "Solution A*·B (simplifiée).",
          "from automata_extensions.equations import arden\nstr(arden('a', 'b|c'))"),
         ("Equation", "Équation linéaire droite X = Σ coefficient·Y + constante.",
          "from automata_extensions.equations import Equation\n"
          "from automata_extensions.regex import symbol, EPS\n"
          "print(Equation('X', {'X': symbol('a')}, EPS))"),
         ("Equation.copy", "Copie indépendante de l'équation.",
          "from automata_extensions.equations import Equation\n"
          "e = Equation('X')\ne.copy() == e, e.copy() is e"),
         ("LinearSystem", "Système d'équations linéaires droites à résoudre.",
          "from automata_extensions.equations import Equation, LinearSystem\n"
          "from automata_extensions.regex import symbol, EPS, EMPTY\n"
          "s = LinearSystem([Equation('X', {'X': symbol('a'), 'Y': symbol('b')}),\n"
          "                  Equation('Y', {'Y': symbol('b')}, EPS)], target='X')\n"
          "str(s.solve()['X'])"),
         ("LinearSystem.from_automaton", "Système associé à un automate.",
          "from automata_extensions.equations import LinearSystem\n"
          "print(LinearSystem.from_automaton(d))"),
         ("LinearSystem.solve_with_steps", "Solutions et journal de la résolution (élimination de Gauss + Arden).",
          "from automata_extensions.equations import LinearSystem\n"
          "solution, steps = LinearSystem.from_automaton(d).solve_with_steps()\n"
          "len(steps), str(solution['0'])"),
         ("LinearSystem.solve", "Solutions de toutes les inconnues.",
          "from automata_extensions.equations import LinearSystem\n"
          "sorted(LinearSystem.from_automaton(d).solve())"),
     ]),
    # ------------------------------------------------------------------ #
    ("Grammaires (items 55, 56)",
     "Notation texte : une règle par ligne, alternatives séparées par |, ε ou eps pour le mot "
     "vide ; majuscule = non-terminal ; ligne facultative <code>N: ...</code> pour déclarer des "
     "non-terminaux de plusieurs lettres. <code>Grammar.from_string</code> renvoie la classe la "
     "plus précise de la hiérarchie de Chomsky.",
     [
         ("Grammar", "Grammaire générale (type 0) G = (N, T, P, S), immuable.",
          "from automata_extensions.grammar import Grammar\n"
          "g = Grammar.from_string('S -> aSb | ε')\nprint(g)"),
         ("Grammar.from_string", "Lit une grammaire et renvoie la classe la plus spécifique.",
          "from automata_extensions.grammar import Grammar\n"
          "type(Grammar.from_string('S -> aS | b')).__name__"),
         ("Grammar.specialize", "Même grammaire, comme instance de la classe la plus précise.",
          "from automata_extensions.grammar import Grammar\n"
          "g = Grammar({'S'}, {'a'}, [('S', 'aS'), ('S', '')], 'S')\n"
          "type(g).__name__, type(g.specialize()).__name__"),
         ("Grammar.rules", "Parties droites des règles d'un non-terminal.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aS | b').rules('S')"),
         ("Grammar.is_context_sensitive", "Type 1 (non contractante).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ab').is_context_sensitive()"),
         ("Grammar.is_context_free", "Type 2 (partie gauche = un non-terminal).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').is_context_free()"),
         ("Grammar.is_right_linear", "Parties droites de la forme w ou wB.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aS | b').is_right_linear()"),
         ("Grammar.is_left_linear", "Parties droites de la forme w ou Bw.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> Sa | b').is_left_linear()"),
         ("Grammar.is_regular", "Type 3 (linéaire droite ou gauche).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').is_regular()"),
         ("Grammar.chomsky_type", "Type dans la hiérarchie de Chomsky (3, 2, 1 ou 0).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSBC | aBC\\nCB -> BC\\naB -> ab\\nbB -> bb\\nbC -> bc\\ncC -> cc').chomsky_type()"),
         ("Grammar.derive", "Un pas de dérivation (application d'une règle à une position).",
          "from automata_extensions.grammar import Grammar\n"
          "g = Grammar.from_string('S -> aSb | ε')\ng.derive('aSb', ('S', 'aSb'))"),
         ("Grammar.successors", "Toutes les formes obtenues en un pas.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').successors('S')"),
         ("Grammar.find_derivation",
          "Dérivation la plus courte par parcours en largeur (exacte pour les types 1 à 3, bornée pour le type 0).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ab').find_derivation('aabb')"),
         ("Grammar.accepts", "Appartenance d'un mot.",
          "from automata_extensions.grammar import Grammar\n"
          "g = Grammar.from_string('S -> aSBC | aBC\\nCB -> BC\\naB -> ab\\nbB -> bb\\nbC -> bc\\ncC -> cc')\n"
          "g.accepts('aabbcc'), g.accepts('aabbc')"),
         ("Grammar.derivation_string", "Dérivation sous forme de texte.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ab').derivation_string('aabb')"),
         ("Grammar.words", "Mots du langage de longueur au plus k.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').words(4)"),
         ("UnrestrictedGrammar", "Grammaire de type 0.",
          "from automata_extensions.grammar import Grammar\n"
          "type(Grammar.from_string('S -> aSb | SS\\nbS -> ε')).__name__"),
         ("ContextSensitiveGrammar", "Grammaire de type 1 (appartenance décidable).",
          "from automata_extensions.grammar import Grammar\n"
          "type(Grammar.from_string('S -> aSBC | aBC\\nCB -> BC\\naB -> ab\\nbB -> bb\\nbC -> bc\\ncC -> cc')).__name__"),
         ("ContextFreeGrammar", "Grammaire hors-contexte (type 2).",
          "from automata_extensions.grammar import ContextFreeGrammar\n"
          "g = ContextFreeGrammar.from_string('E -> E+T | T\\nT -> T*F | F\\nF -> (E) | a')\n"
          "g.accepts('a+a*a')"),
         ("ContextFreeGrammar.from_string", "Lit une grammaire qui doit être hors-contexte.",
          "from automata_extensions.grammar import ContextFreeGrammar\n"
          "type(ContextFreeGrammar.from_string('S -> aS | b')).__name__"),
         ("ContextFreeGrammar.nullable_nonterminals", "Non-terminaux qui dérivent ε.",
          "from automata_extensions.grammar import Grammar\n"
          "sorted(Grammar.from_string('S -> AB\\nA -> ε | a\\nB -> b').nullable_nonterminals())"),
         ("ContextFreeGrammar.productive_nonterminals", "Non-terminaux qui dérivent un mot terminal.",
          "from automata_extensions.grammar import Grammar\n"
          "sorted(Grammar.from_string('S -> a | A\\nA -> aA').productive_nonterminals())"),
         ("ContextFreeGrammar.accessible_nonterminals", "Non-terminaux atteignables depuis l'axiome.",
          "from automata_extensions.grammar import Grammar\n"
          "sorted(Grammar.from_string('S -> a\\nB -> b').accessible_nonterminals())"),
         ("ContextFreeGrammar.is_empty", "Langage vide (axiome improductif).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aS').is_empty()"),
         ("ContextFreeGrammar.accepts", "Appartenance par l'algorithme d'Earley.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').accepts('aaabbb')"),
         ("ContextFreeGrammar.parse", "Arbre de dérivation (ParseTree) d'un mot, ou None (item 56).",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> aSb | ε').parse('ab').draw())"),
         ("ContextFreeGrammar.leftmost_derivation", "Dérivation gauche (liste de formes).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').leftmost_derivation('ab')"),
         ("ContextFreeGrammar.rightmost_derivation", "Dérivation droite.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').rightmost_derivation('ab')"),
         ("ContextFreeGrammar.derivation_string", "Dérivation gauche sous forme de texte.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').derivation_string('aabb')"),
         ("ContextFreeGrammar.remove_useless", "Supprime les symboles improductifs puis inaccessibles.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> a | A\\nA -> aA\\nB -> b').remove_useless())"),
         ("ContextFreeGrammar.remove_epsilon", "Supprime les ε-productions.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> aSb | ε').remove_epsilon())"),
         ("ContextFreeGrammar.remove_unit", "Supprime les productions unitaires A → B.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> A | b\\nA -> a').remove_unit())"),
         ("ContextFreeGrammar.simplify", "Nettoyage, avec options epsilon=True et unit=True.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> A | aS\\nA -> B | ε\\nB -> bB').simplify())"),
         ("ContextFreeGrammar.to_cnf", "Forme normale de Chomsky.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> aSb | ab').to_cnf())"),
         ("ContextFreeGrammar.is_cnf", "Teste la forme normale de Chomsky.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').is_cnf()"),
         ("ContextFreeGrammar.cyk", "Algorithme CYK (résultat et table).",
          "from automata_extensions.grammar import Grammar\n"
          "ok, table = Grammar.from_string('S -> aSb | ab').cyk('aabb')\nok, len(table)"),
         ("ContextFreeGrammar.to_regex_ast",
          "Expression régulière (AST) par substitution et Arden ; NotStronglyRegularError sinon.",
          "from automata_extensions.grammar import Grammar\n"
          "str(Grammar.from_string('S -> AB | aA\\nA -> a\\nB -> b').to_regex_ast())"),
         ("ContextFreeGrammar.to_regex", "Expression régulière (texte), None si langage vide.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aS | b').to_regex()"),
         ("ContextFreeGrammar.to_nfa", "NFA (via l'expression régulière et Thompson).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').to_nfa().accepts('ab')"),
         ("ContextFreeGrammar.to_pda", "Automate à pile équivalent (acceptation par pile vide).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').to_pda().accepts('aabb')"),
         ("RegularGrammar", "Grammaire régulière (linéaire droite ou gauche).",
          "from automata_extensions.grammar import Grammar\n"
          "type(Grammar.from_string('S -> aS | bA\\nA -> bA | ε')).__name__"),
         ("RegularGrammar.to_nfa", "NFA : un état par non-terminal, plus un état final (item 55).",
          "from automata_extensions.grammar import Grammar\n"
          "a = Grammar.from_string('S -> aS | bA\\nA -> bA | ε').to_nfa()\n"
          "sorted(a.states), a.accepts('aabb')"),
         ("Production", "Règle lhs → rhs (tuples de symboles).",
          "from automata_extensions.grammar import Grammar\n"
          "str(Grammar.from_string('S -> aSb').productions[0])"),
         ("NotStronglyRegularError", "Levée quand une grammaire ne se ramène pas à une expression par Arden.",
          "from automata_extensions.grammar import Grammar, NotStronglyRegularError\n"
          "try:\n    Grammar.from_string('S -> aSb | ε').to_regex()\n"
          "except NotStronglyRegularError:\n    print('aⁿbⁿ : non régulier')"),
         ("GrammarSyntaxError", "Erreur de lecture d'une grammaire.",
          "from automata_extensions.grammar import Grammar, GrammarSyntaxError\n"
          "try:\n    Grammar.from_string('S -> a, A -> b')\n"
          "except GrammarSyntaxError as e:\n    print(e)"),
         ("automata_extensions.grammar.parser:parse_grammar_text",
          "Lecture bas niveau : (non-terminaux, terminaux, productions, axiome).",
          "from automata_extensions.grammar import parse_grammar_text\n"
          "parse_grammar_text('S -> aS | b')"),
         ("EarleyParser", "Analyseur d'Earley pour toute grammaire hors-contexte.",
          "from automata_extensions.grammar import EarleyParser\n"
          "p = EarleyParser([('S', ('a', 'S')), ('S', ())], 'S', frozenset({'S'}), frozenset({'S'}))\n"
          "p.recognize('aaa')"),
         ("EarleyParser.chart", "Les ensembles d'Earley E_0 ... E_n.",
          "from automata_extensions.grammar import EarleyParser\n"
          "p = EarleyParser([('S', ('a',))], 'S', frozenset({'S'}), frozenset())\n"
          "[sorted(e) for e in p.chart('a')]"),
         ("EarleyParser.recognize", "Reconnaissance du mot.",
          "from automata_extensions.grammar import EarleyParser\n"
          "EarleyParser([('S', ('a',))], 'S', frozenset({'S'}), frozenset()).recognize('b')"),
         ("EarleyParser.parse", "Arbre de dérivation reconstruit à partir de la table.",
          "from automata_extensions.grammar import EarleyParser\n"
          "str(EarleyParser([('S', ('a',))], 'S', frozenset({'S'}), frozenset()).parse('a'))"),
         ("ParseTree", "Arbre de dérivation (racine Node).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').parse('ab')"),
         ("ParseTree.word", "Mot dérivé (feuilles de gauche à droite).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').parse('aabb').word()"),
         ("ParseTree.depth", "Hauteur de l'arbre.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').parse('aabb').depth()"),
         ("ParseTree.draw", "Dessin ASCII.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> AB\\nA -> a\\nB -> b').parse('ab').draw())"),
         ("ParseTree.leftmost_derivation", "Formes de la dérivation gauche.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').parse('ab').leftmost_derivation()"),
         ("ParseTree.rightmost_derivation", "Formes de la dérivation droite.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').parse('ab').rightmost_derivation()"),
         ("ParseTree.leftmost_derivation_string", "Dérivation gauche S ⇒ ... ⇒ w.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').parse('ab').leftmost_derivation_string()"),
         ("ParseTree.rightmost_derivation_string", "Dérivation droite S ⇒ ... ⇒ w.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> AB\\nA -> a\\nB -> b').parse('ab').rightmost_derivation_string()"),
         ("ParseTree.sequence", "Dérivation compacte « 0 => a1 => ... ».",
          "d.derivation_tree('aaa').sequence()"),
         ("ParseTree.to_dot", "Description DOT de l'arbre.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> a').parse('a').to_dot())"),
         ("ParseTree.to_svg", "Dessin SVG (Graphviz).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> a').parse('a').to_svg()[:38]"),
         ("Node", "Nœud interne : non-terminal et enfants.",
          "from automata_extensions.grammar import Grammar\n"
          "str(Grammar.from_string('S -> aSb | ε').parse('ab').root)"),
         ("Node.word", "Mot dérivé par le sous-arbre.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').parse('aabb').root.children[1].word()"),
         ("Leaf", "Feuille : terminal ou ε.",
          "from automata_extensions.grammar import Leaf\nLeaf('a')"),
         ("Leaf.word", "Mot de la feuille (vide pour ε).",
          "from automata_extensions.grammar import Leaf\nLeaf('a').word(), Leaf('ε').word()"),
     ]),
    # ------------------------------------------------------------------ #
    ("Automates à pile : traces (module pda)",
     "Les classes d'automates à pile d'automata-lib, avec une trace de l'exécution qui "
     "montre le contenu de la pile (sommet à gauche) à chaque étape.",
     [
         ("ExtendedNPDA", "NPDA d'automata-lib avec traces.",
          "from automata_extensions.grammar import Grammar\n"
          "type(Grammar.from_string('S -> aSb | ε').to_pda()).__name__"),
         ("ExtendedDPDA", "DPDA d'automata-lib avec traces.",
          "from automata_extensions.pda import ExtendedDPDA\n"
          "p = ExtendedDPDA(states={'q0', 'q1', 'q2'}, input_symbols={'a', 'b'},\n"
          "    stack_symbols={'0', '1'},\n"
          "    transitions={'q0': {'a': {'0': ('q0', ('1', '0')), '1': ('q0', ('1', '1'))},\n"
          "                        'b': {'1': ('q1', '')}},\n"
          "                 'q1': {'b': {'1': ('q1', '')}, '': {'0': ('q2', ('0',))}}},\n"
          "    initial_state='q0', initial_stack_symbol='0', final_states={'q2'},\n"
          "    acceptance_mode='final_state')\n"
          "p.accepts('aabb'), p.accepts('aab')"),
         ("PDATraceMixin", "Mixin ajoutant les traces aux automates à pile.",
          "from automata_extensions.pda import PDATraceMixin, ExtendedNPDA\n"
          "issubclass(ExtendedNPDA, PDATraceMixin)"),
         ("PDATraceMixin.input_parameters", "Paramètres du constructeur (pour copy()).",
          "from automata_extensions.grammar import Grammar\n"
          "sorted(Grammar.from_string('S -> a').to_pda().input_parameters)"),
         ("PDATraceMixin.trace", "Configurations (état, entrée restante, pile) d'une exécution acceptante.",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').to_pda().trace('ab')"),
         ("PDATraceMixin.accepts", "Appartenance par recherche bornée (termine toujours).",
          "from automata_extensions.grammar import Grammar\n"
          "Grammar.from_string('S -> aSb | ε').to_pda().accepts('aab')"),
         ("PDATraceMixin.trace_table", "La trace sous forme de tableau.",
          "from automata_extensions.grammar import Grammar\n"
          "print(Grammar.from_string('S -> aSb | ε').to_pda().trace_table('ab'))"),
         ("automata_extensions.pda.pda:format_trace", "Met en forme une trace.",
          "from automata_extensions.pda.pda import format_trace\n"
          "print(format_trace([('q', 'a', 'S'), ('q', 'ε', 'ε')]))"),
     ]),
    # ------------------------------------------------------------------ #
    ("L'interface Language",
     "Un langage régulier vu comme un objet mathématique, stocké sous forme de son DFA minimal "
     "complet (représentant canonique) : deux objets sont égaux s'ils désignent le même "
     "ensemble de mots.",
     [
         ("Language", "Langage régulier construit à partir de n'importe quel automate.",
          "from automata_extensions import Language\nLanguage(d) == Language(d.minimize())"),
         ("Language.from_regex", "Depuis une expression régulière.",
          "from automata_extensions import Language\n'abb' in Language.from_regex('(a|b)*abb')"),
         ("Language.from_words", "Langage fini donné par ses mots.",
          "from automata_extensions import Language\nLanguage.from_words(['ab', 'b']).enumerate(3)"),
         ("Language.from_grammar", "Depuis une grammaire régulière.",
          "from automata_extensions import Language\nLanguage.from_grammar('S -> aS | b').enumerate(2)"),
         ("Language.empty", "Langage vide sur un alphabet.",
          "from automata_extensions import Language\nLanguage.empty('ab').is_empty()"),
         ("Language.universal", "Σ*.",
          "from automata_extensions import Language\nLanguage.universal('ab').is_universal()"),
         ("Language.alphabet", "L'alphabet.",
          "from automata_extensions import Language\nsorted(Language(d).alphabet)"),
         ("Language.accepts", "Appartenance (aussi avec l'opérateur in).",
          "from automata_extensions import Language\nLanguage(d).accepts('aaa'), 'a' in Language(d)"),
         ("Language.enumerate", "Mots de longueur au plus k, ordre radiciel.",
          "from automata_extensions import Language\nLanguage.from_regex('a*b').enumerate(3)"),
         ("Language.shortest_word", "Plus petit mot.",
          "from automata_extensions import Language\nLanguage.from_regex('(a|b)*abb').shortest_word()"),
         ("Language.is_empty", "L = ∅ ?",
          "from automata_extensions import Language\nLanguage(d).is_empty()"),
         ("Language.is_finite", "L fini ?",
          "from automata_extensions import Language\nLanguage.from_words(['a']).is_finite()"),
         ("Language.is_universal", "L = Σ* ?",
          "from automata_extensions import Language\nLanguage(d).is_universal()"),
         ("Language.cardinality", "Nombre de mots (None si infini).",
          "from automata_extensions import Language\n"
          "Language.from_regex('(a|b)(a|b)').cardinality(), Language(d).cardinality()"),
         ("Language.to_dfa", "DFA minimal complet.",
          "from automata_extensions import Language\nlen(Language(n).to_dfa().states)"),
         ("Language.to_nfa", "Un NFA du langage.",
          "from automata_extensions import Language\ntype(Language(d).to_nfa()).__name__"),
         ("Language.to_regex", "Une expression régulière courte.",
          "from automata_extensions import Language\nLanguage(d).to_regex()"),
         ("Language.to_grammar", "Grammaire linéaire droite.",
          "from automata_extensions import Language\nprint(Language.from_regex('ab*').to_grammar())"),
         ("Language.to_cfg", "Grammaire hors-contexte (ici linéaire droite).",
          "from automata_extensions import Language\nLanguage.from_regex('ab*').to_cfg().is_context_free()"),
         ("Language.union", "L ∪ M (opérateur |).",
          "from automata_extensions import Language\n"
          "(Language.from_words(['a']) | Language.from_words(['b'])).enumerate(1)"),
         ("Language.intersection", "L ∩ M (opérateur &).",
          "from automata_extensions import Language\n"
          "(Language.from_regex('a*') & Language.from_regex('(aa)*b?')).enumerate(4)"),
         ("Language.difference", "L \\ M (opérateur -).",
          "from automata_extensions import Language\n"
          "(Language.from_regex('a*') - Language.from_regex('(aa)*')).enumerate(5)"),
         ("Language.symmetric_difference", "L Δ M (opérateur ^).",
          "from automata_extensions import Language\n"
          "(Language.from_words(['a', 'b']) ^ Language.from_words(['b', 'c'])).enumerate(1)"),
         ("Language.complement", "Σ* \\ L (opérateur ~).",
          "from automata_extensions import Language\n(~Language(d)).accepts('a')"),
         ("Language.concatenate", "L·M (opérateur +).",
          "from automata_extensions import Language\n"
          "(Language.from_words(['a', 'b']) + Language.from_words(['c'])).enumerate(2)"),
         ("Language.star", "L*.",
          "from automata_extensions import Language\nLanguage.from_words(['ab']).star().enumerate(4)"),
         ("Language.plus", "L⁺ = L·L*.",
          "from automata_extensions import Language\nLanguage.from_words(['a']).plus().enumerate(2)"),
         ("Language.power", "Lⁿ.",
          "from automata_extensions import Language\nLanguage.from_words(['a', 'b']).power(2).enumerate(2)"),
         ("Language.reverse", "Langage miroir.",
          "from automata_extensions import Language\nLanguage.from_words(['abc']).reverse().enumerate(3)"),
         ("Language.shuffle", "Mélange (shuffle) de deux langages.",
          "from automata_extensions import Language\n"
          "sorted(Language.from_words(['ab']).shuffle(Language.from_words(['c'])).enumerate(3))"),
         ("Language.left_quotient", "u⁻¹L.",
          "from automata_extensions import Language\nLanguage.from_regex('abc|abd').left_quotient('ab').enumerate(1)"),
         ("Language.right_quotient", "L·u⁻¹.",
          "from automata_extensions import Language\nLanguage.from_regex('abc|bc').right_quotient('c').enumerate(2)"),
         ("Language.prefixes", "Ensemble des préfixes.",
          "from automata_extensions import Language\nLanguage.from_words(['ab']).prefixes().enumerate(2)"),
         ("Language.isdisjoint", "L ∩ M = ∅ ?",
          "from automata_extensions import Language\nLanguage(d).isdisjoint(~Language(d))"),
         ("Language.distinguishing_word", "Plus court mot dans un seul des deux langages.",
          "from automata_extensions import Language\n"
          "Language.from_regex('a*').distinguishing_word(Language.from_regex('a*|b'))"),
     ]),
    # ------------------------------------------------------------------ #
    ("Générateur d'exercices",
     "Exercices reproductibles (graine) avec énoncé et corrigé calculés par la bibliothèque.",
     [
         ("automata_extensions.exercises:random_dfa", "DFA aléatoire dont tous les états sont accessibles.",
          "from automata_extensions import random_dfa\na = random_dfa(4, seed=1)\nlen(a.states), a.is_complete()"),
         ("automata_extensions.exercises:random_regex", "Expression régulière aléatoire de profondeur bornée.",
          "import random\nfrom automata_extensions.exercises import random_regex\n"
          "random_regex(3, 'ab', random.Random(4))"),
         ("automata_extensions.exercises:describe", "Table de transitions d'un automate en texte.",
          "from automata_extensions.exercises import describe\nprint(describe(d))"),
         ("Exercise", "Un exercice : titre, énoncé, corrigé, données.",
          "from automata_extensions import ExerciseGenerator\n"
          "print(ExerciseGenerator(seed=2).complement())"),
         ("Exercise.with_solution", "Énoncé suivi du corrigé.",
          "from automata_extensions import ExerciseGenerator\n"
          "print(ExerciseGenerator(seed=1).regex_to_automaton().with_solution())"),
         ("Exercise.to_markdown", "Version Markdown (corrigé repliable).",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=1).membership().to_markdown().splitlines()[0]"),
         ("ExerciseGenerator", "Générateur reproductible.",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=1).rng.random() == ExerciseGenerator(seed=1).rng.random()"),
         ("ExerciseGenerator.membership", "Reconnaissance de mots (corrigé : les exécutions).",
          "from automata_extensions import ExerciseGenerator\n"
          "print(ExerciseGenerator(seed=3).membership().solution)"),
         ("ExerciseGenerator.determinization", "Déterminisation d'un petit NFA.",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=3).determinization().title"),
         ("ExerciseGenerator.minimization", "Minimisation d'un DFA contenant des états redondants.",
          "from automata_extensions import ExerciseGenerator\n"
          "e = ExerciseGenerator(seed=3).minimization()\n"
          "len(e.data['automaton'].states), len(e.data['minimal'].states)"),
         ("ExerciseGenerator.regex_to_automaton", "Expression → automate.",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=3).regex_to_automaton().data['regex']"),
         ("ExerciseGenerator.automaton_to_regex", "Automate → expression (Arden).",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=3).automaton_to_regex().title"),
         ("ExerciseGenerator.equivalence", "Équivalence de deux automates, avec contre-exemple.",
          "from automata_extensions import ExerciseGenerator\n"
          "print(ExerciseGenerator(seed=4).equivalence().solution)"),
         ("ExerciseGenerator.complement", "Complémentaire d'un DFA éventuellement partiel.",
          "from automata_extensions import ExerciseGenerator\n"
          "ExerciseGenerator(seed=3).complement().title"),
         ("ExerciseGenerator.sheet", "Une feuille : un exercice de chaque sorte.",
          "from automata_extensions import ExerciseGenerator\n"
          "[e.title for e in ExerciseGenerator(seed=3).sheet()]"),
     ]),
    # ------------------------------------------------------------------ #
    ("Utilitaires",
     "Ordre déterministe des états (sorties reproductibles) et correctif d'automata-lib.",
     [
         ("automata_extensions.utils.ordering:state_key", "Clé de tri des états (entiers, puis texte, puis ensembles).",
          "from automata_extensions.utils.ordering import state_key\nsorted([2, 'b', 10, 'a'], key=state_key)"),
         ("automata_extensions.utils.ordering:sorted_states", "Tri déterministe d'états hétérogènes.",
          "from automata_extensions.utils import sorted_states\nsorted_states({frozenset({2}), 'x', 1})"),
         ("automata_extensions.utils.ordering:fresh_state", "Nom d'état inutilisé.",
          "from automata_extensions.utils import fresh_state\nfresh_state({'q', 'q1'}, 'q')"),
         ("automata_extensions.utils.ordering:state_label", "Nom lisible d'un état ({a,b}, (p,q)).",
          "from automata_extensions.utils import state_label\nstate_label(frozenset({'b', 'a'})), state_label(('p', 'q'))"),
         ("automata_extensions.utils.patches:patch_cached_method",
          "Corrige le bug de cached_method d'automata-lib (appliqué à l'import ; False s'il l'est déjà).",
          "from automata_extensions.utils import patch_cached_method\n"
          "from automata_extensions.fa import ExtendedDFA\n"
          "a = ExtendedDFA.from_regex('ab*')\n"
          "patch_cached_method(), (a - a).isempty()"),
     ]),
]
