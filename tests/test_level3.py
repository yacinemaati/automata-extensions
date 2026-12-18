"""Level 3, items 55-62: grammars, derivation trees, Myhill-Nerode,
residuals, morphisms, syntactic monoid; plus PDA, Language, exercises."""

import pytest
from conftest import all_words, random_dfas, same_language

from automata_extensions import ExerciseGenerator, Language, random_dfa
from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import (
    ContextFreeGrammar,
    ContextSensitiveGrammar,
    Grammar,
    GrammarSyntaxError,
    NotStronglyRegularError,
    RegularGrammar,
    UnrestrictedGrammar,
)
from automata_extensions.utils import patch_cached_method

ANBN = "S -> aSb | ε"
EXPR = "E -> E+T | T\nT -> T*F | F\nF -> (E) | a"
ANBNCN = "S -> aSBC | aBC\nCB -> BC\naB -> ab\nbB -> bb\nbC -> bc\ncC -> cc"


# -- grammar parsing and the Chomsky hierarchy ------------------------------ #
class TestGrammarParsing:
    def test_classes(self):
        assert isinstance(Grammar.from_string("S -> aS | b"), RegularGrammar)
        assert type(Grammar.from_string(ANBN)) is ContextFreeGrammar
        assert type(Grammar.from_string(ANBNCN)) is ContextSensitiveGrammar
        assert type(Grammar.from_string("S -> aSb | SS\nbS -> ε")) is UnrestrictedGrammar

    def test_chomsky_type(self):
        types = [Grammar.from_string(t).chomsky_type()
                 for t in ("S -> aS | b", ANBN, ANBNCN)]
        assert types == [3, 2, 1]

    def test_compact_and_spaced_notation(self):
        a = Grammar.from_string("S -> abS | b")
        b = Grammar.from_string("S -> a b S | b")
        assert a == b

    def test_declared_names(self):
        g = Grammar.from_string("N: S AB\nS -> AB b\nAB -> aAB | a")
        assert g.nonterminals == {"S", "AB"} and g.accepts("aab")

    def test_multichar_names(self):
        g = Grammar.from_string("Expr -> Expr + Term | Term\nTerm -> a")
        assert g.accepts("a+a+a") and "Expr" in g.nonterminals

    def test_errors(self):
        with pytest.raises(GrammarSyntaxError):
            Grammar.from_string("S aS")
        with pytest.raises(GrammarSyntaxError):
            Grammar.from_string("")
        with pytest.raises(GrammarSyntaxError):
            Grammar.from_string("S -> a, A -> b")  # commas: one rule per line
        with pytest.raises(ValueError):
            ContextFreeGrammar.from_string(ANBNCN)

    def test_str_round_trip(self):
        g = Grammar.from_string(EXPR)
        assert Grammar.from_string(str(g).replace("→", "->")) == g


# -- derivations, parse trees (item 56) ------------------------------------- #
class TestDerivations:
    def test_derive(self):
        g = Grammar.from_string(ANBN)
        form = g.derive("S", ("S", "aSb"))
        assert g.derive(form, ("S", "")) == ("a", "b")
        with pytest.raises(ValueError):
            g.derive("ab", ("S", "aSb"))

    def test_parse_tree(self):
        tree = Grammar.from_string(ANBN).parse("aabb")
        assert tree.word() == "aabb" and tree.depth() == 3
        assert tree.leftmost_derivation_string() == "S ⇒ aSb ⇒ aaSbb ⇒ aabb"
        assert "digraph" in tree.to_dot()
        assert "<svg" in tree.to_svg()

    def test_leftmost_rightmost(self):
        g = Grammar.from_string("S -> AB\nA -> a\nB -> b")
        left = g.leftmost_derivation("ab")
        right = g.rightmost_derivation("ab")
        assert left[1] == right[1] == ("A", "B")
        assert left[2] == ("a", "B") and right[2] == ("A", "b")

    def test_parse_rejects(self):
        assert Grammar.from_string(ANBN).parse("aab") is None

    def test_ambiguous_and_left_recursive(self):
        g = Grammar.from_string("E -> E+E | E*E | a")
        assert g.parse("a+a*a").word() == "a+a*a"

    def test_epsilon_and_empty_word(self):
        g = Grammar.from_string("S -> AB\nA -> a | ε\nB -> b | ε")
        assert g.accepts("") and g.accepts("a") and g.accepts("ab") and not g.accepts("ba")

    def test_earley_matches_brute_force(self):
        g = Grammar.from_string(EXPR)
        cnf = g.to_cnf()
        for w in ["a", "a+a", "(a)", "a*a+a", "a+", "()", "(a+a)*a", "+a"]:
            assert g.accepts(w) == cnf.cyk(w)[0] == Grammar.accepts(cnf, w)

    def test_context_sensitive_membership(self):
        g = Grammar.from_string(ANBNCN)
        assert g.accepts("abc") and g.accepts("aabbcc")
        assert not g.accepts("aabbc") and not g.accepts("abcabc")
        assert g.derivation_string("abc").startswith("S ⇒")

    def test_words(self):
        assert Grammar.from_string(ANBN).words(4) == ["", "ab", "aabb"]


# -- transformations ---------------------------------------------------------- #
class TestGrammarTransformations:
    def test_useless(self):
        g = ContextFreeGrammar.from_string("S -> a | A\nA -> aA\nB -> b")
        assert g.productive_nonterminals() == {"S", "B"}  # A loops forever
        assert g.accessible_nonterminals() == {"S", "A"}  # B is unreachable
        assert str(g.remove_useless()) == "S → a"

    def test_empty_language(self):
        g = ContextFreeGrammar.from_string("S -> aS")
        assert g.is_empty() and g.remove_useless().productions == ()
        assert g.to_regex() is None

    def test_epsilon_and_unit_removal_keep_language(self):
        g = Grammar.from_string("S -> AB | a\nA -> aA | ε\nB -> b | A")
        h = g.simplify(epsilon=True, unit=True)
        assert all(p.rhs or p.lhs == (h.start,) for p in h.productions)
        assert g.words(4) == h.words(4)

    def test_cnf(self):
        g = Grammar.from_string(EXPR)
        cnf = g.to_cnf()
        assert cnf.is_cnf() and not g.is_cnf()
        assert g.words(3) == cnf.words(3)

    def test_nullable(self):
        g = Grammar.from_string("S -> AB\nA -> ε\nB -> A | b")
        assert g.nullable_nonterminals() == {"S", "A", "B"}


# -- item 55: grammar ↔ automaton --------------------------------------------- #
class TestGrammarAutomaton:
    def test_right_linear_to_nfa(self):
        n = Grammar.from_string("S -> abS | bcS | bbS | a | b").to_nfa()
        assert n.accepts("bcbba") and not n.accepts("bcbbc")
        assert ExtendedNFA.from_grammar_string("S -> aS | b").accepts("aab")

    def test_left_linear_to_nfa(self):
        g = Grammar.from_string("S -> Sa | Ab\nA -> b")
        assert g.is_left_linear() and not g.is_right_linear()
        assert g.to_nfa().language_equals(ExtendedNFA.from_regex("bba*"))

    def test_strongly_regular(self):
        g = Grammar.from_string("S -> AB | aA\nA -> a\nB -> b")
        n = ExtendedNFA.from_grammar(g)
        assert sorted(w for w in all_words(max_length=2) if n.accepts(w)) == ["aa", "ab"]

    def test_not_strongly_regular(self):
        with pytest.raises(NotStronglyRegularError):
            Grammar.from_string(ANBN).to_nfa()

    def test_to_regex(self):
        assert Grammar.from_string("S -> aS | b").to_regex() == "a*b"

    @pytest.mark.parametrize("dfa", random_dfas(15))
    def test_automaton_grammar_round_trip(self, dfa):
        right = dfa.to_grammar()
        left = dfa.to_left_grammar()
        assert right.is_right_linear() and left.is_left_linear()
        assert right.to_nfa().language_equals(dfa)
        assert left.to_nfa().language_equals(dfa)

    def test_derivation_tree_of_automaton(self, d):
        assert d.derivation_tree("aaa").sequence() == "0 => a1 => aa2 => aaa0 => aaa"
        assert d.derivation_tree("a") is None

    def test_to_pda(self):
        pda = Grammar.from_string(ANBN).to_pda()
        assert pda.accepts("aabb") and not pda.accepts("aab")
        trace = pda.trace("ab")
        assert trace[0][2] == "S" and trace[-1] == ("q", "ε", "ε")
        assert "stack" in pda.trace_table("ab")
        assert pda.trace_table("ba") == "rejected"


# -- items 30, 59-62: algebra --------------------------------------------------- #
class TestAlgebra:
    def test_myhill_nerode(self, d):
        p = d.myhill_nerode_partition()
        assert p.index == 3 == d.myhill_nerode_index()
        assert d.myhill_nerode_classes() == ["ε", "a", "aa"]
        assert p.equivalent("ab", "ba") and not p.equivalent("a", "aa")
        assert p.separating_suffix("a", "aa") in ("a", "aa")
        assert "class" in p.table()

    def test_myhill_nerode_counts_sink(self):
        # ab*: classes ε, a, and the dead class b
        assert ExtendedDFA.from_regex("ab*").myhill_nerode_index() == 3

    def test_residuals(self):
        r = ExtendedDFA.from_regex("ab*").residuals()
        assert set(r) == {"", "a", "b"}
        assert r["a"].language_equals(ExtendedDFA.from_regex("b*"))

    def test_residual_automaton(self, d):
        assert sorted(d.residual_automaton().states) == ["q0", "q1", "q2"]
        words = d.residual_automaton(names="words")
        assert "L" in words.states and words.language_equals(d)
        with pytest.raises(ValueError):
            d.residual_automaton(names="bad")

    def test_morphisms(self, d):
        assert d.is_morphism_to(d, {"0": "0", "1": "1", "2": "2"})
        assert not d.is_morphism_to(d, {"0": "1", "1": "2", "2": "0"})
        big = ExtendedDFA(states=set(range(6)), input_symbols={"a", "b"},
                          transitions={i: {"a": (i + 1) % 6, "b": i} for i in range(6)},
                          initial_state=0, final_states={0, 3})
        h = big.find_morphism_to(d)
        assert h == {i: str(i % 3) for i in range(6)}

    def test_quotient_by(self, d):
        q = d.quotient_by({"0": "0", "1": "0", "2": "2"})
        assert sorted(q.states) == ["0", "2"]
        assert d.language_subset(q)  # a quotient can only enlarge the language

    def test_project(self, d):
        p = d.project({"a": "x", "b": None})
        assert p.accepts("xxx") and not p.accepts("xx") and p.accepts("")

    def test_inverse_project(self, d):
        h = d.inverse_project({"c": "a", "e": "b"})
        assert h.accepts("ccc") and h.accepts("eee") and not h.accepts("c")

    def test_syntactic_monoid(self, d):
        m = d.syntactic_monoid()
        assert len(m) == 3 and m.is_group() and m.is_commutative()
        assert m.multiply("a", "aa") == "ε"
        assert m.idempotents() == ["ε"]
        assert not m.is_aperiodic() and not d.is_star_free()
        assert "|" in m.cayley_table()

    def test_aperiodic_star_free(self):
        assert ExtendedDFA.from_regex("(ab)*", input_symbols={"a", "b"}).is_star_free()
        assert not ExtendedDFA.from_regex("(aa)*", input_symbols={"a"}).is_star_free()

    def test_transition_monoid_relations(self):
        m = ExtendedDFA.from_regex("a*b", input_symbols={"a", "b"}).transition_monoid()
        assert len(m.relations()) > 0
        assert set(m.accepting_elements()) <= set(m.elements_words())


# -- PDA, Language, exercises, patch ------------------------------------------ #
class TestLanguage:
    def test_membership_and_operations(self):
        L = Language.from_regex("(a|b)*abb")
        M = Language.from_words(["abb", "b"])
        assert "aabb" in L and "abba" not in L
        assert (L & M).enumerate(5) == ["abb"]
        assert (L | M).enumerate(2) == ["b"]
        assert (M - L).enumerate(5) == ["b"]
        assert (~L).accepts("abba")
        assert M.cardinality() == 2 and L.cardinality() is None

    def test_equality_is_semantic(self):
        assert Language.from_regex("(a|b)*") == Language.from_regex("(a*b*)*")
        assert Language.from_regex("a*") < Language.from_regex("(a|b)*")

    def test_concat_star_reverse_shuffle(self):
        ab = Language.from_words(["ab"])
        assert (ab + ab).enumerate(4) == ["abab"]
        assert ab.star().enumerate(4) == ["", "ab", "abab"]
        assert ab.reverse().enumerate(2) == ["ba"]
        assert sorted(ab.shuffle(Language.from_words(["c"])).enumerate(3)) == [
            "abc", "acb", "cab"]
        assert ab.power(0).enumerate(0) == [""]

    def test_quotients_prefixes(self):
        L = Language.from_regex("abc|abd")
        assert L.left_quotient("ab").enumerate(1) == ["c", "d"]
        assert L.right_quotient("c").enumerate(2) == ["ab"]
        assert L.prefixes().enumerate(3) == ["", "a", "ab", "abc", "abd"]

    def test_conversions(self):
        L = Language.from_regex("a*b")
        assert Language.from_regex(L.to_regex()) == L
        assert Language.from_grammar(L.to_grammar()) == L
        assert Language(L.to_nfa()) == L
        assert Language.empty("ab").is_empty() and Language.universal("ab").is_universal()
        assert str(Language.empty("ab")) == "∅"

    def test_distinguishing_word(self):
        assert Language.from_regex("a*").distinguishing_word(Language.from_regex("a*|b")) == "b"


class TestExercises:
    def test_reproducible(self):
        a = [e.statement for e in ExerciseGenerator(seed=5).sheet()]
        b = [e.statement for e in ExerciseGenerator(seed=5).sheet()]
        assert a == b

    def test_solutions_are_correct(self):
        gen = ExerciseGenerator(seed=11)
        for _ in range(5):
            ex = gen.equivalence()
            word = ex.data["counterexample"]
            a, b = ex.data["a"], ex.data["b"]
            if word is None:
                assert a.language_equals(b)
            else:
                assert a.accepts(word) != b.accepts(word)
            m = gen.minimization()
            assert m.data["minimal"].language_equals(m.data["automaton"])
            assert m.data["minimal"].is_minimal()

    def test_markdown(self):
        ex = ExerciseGenerator(seed=0).regex_to_automaton()
        assert ex.to_markdown().startswith("## ") and "Corrigé" in ex.with_solution()

    def test_random_dfa(self):
        a = random_dfa(5, seed=1, complete=False)
        assert a.accessible_states() == a.states and a.final_states


def test_patch_is_idempotent():
    assert patch_cached_method() is False  # already applied at import


def test_cached_method_bug_is_fixed():
    d = ExtendedDFA.from_regex("ab*")
    # with the original automata-lib on Python >= 3.12 this raised
    # RuntimeError: Bound object has been garbage collected
    assert (d - d).isempty() and not (d | d).isempty()


def test_immutability(d):
    before = (set(d.states), dict(d.transitions), set(d.final_states))
    d.trim().minimize().complement().reverse().determinize()
    assert (set(d.states), dict(d.transitions), set(d.final_states)) == before
    with pytest.raises(Exception):
        d.states = set()


def test_method_chaining(with_sink):
    regex = with_sink.trim().minimize().to_regex_elimination()
    assert same_language(ExtendedNFA.from_regex(regex, input_symbols={"a", "b"}), with_sink)
