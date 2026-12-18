"""Items 39-41, 49-54, 57-58: regex AST, derivatives, Thompson, positions,
state elimination, Arden, systems of equations, exports."""

import pytest
from conftest import all_words, random_dfas, random_nfas, same_language

from automata_extensions.equations import Equation, LinearSystem, arden
from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.regex import (
    EMPTY,
    EPS,
    PositionAnalysis,
    RegexSyntaxError,
    brzozowski_dfa,
    derivative,
    parse_regex,
    reverse,
    simplify,
    symbol,
    thompson,
)

REGEXES = ["a", "ab|b", "(a|b)*abb", "a*b*", "(ab)*a?", "(a|ba)*b+", "()", "(a|())(b|())"]


# -- the AST ---------------------------------------------------------------- #
class TestRegexAST:
    def test_parse_and_print(self):
        assert str(parse_regex("(a|b)*abb")) == "(a|b)*abb"
        assert parse_regex("a|()").pretty() == "a|ε"
        assert str(parse_regex("a+")) == "aa*"

    def test_syntax_errors(self):
        for bad in ["(a", "a|*", ")", "*a"]:
            with pytest.raises(RegexSyntaxError):
                parse_regex(bad)

    def test_nullable(self):
        assert parse_regex("a*").nullable() and not parse_regex("a+").nullable()
        assert parse_regex("()").nullable() and not EMPTY.nullable()

    def test_smart_constructors(self):
        a = symbol("a")
        assert (a | EMPTY) == a and (a + EPS) == a and (a + EMPTY) == EMPTY
        assert EMPTY.star() == EPS and a.star().star() == a.star()

    def test_simplify(self):
        assert str(simplify(parse_regex("(a*)*|()"))) == "a*"
        assert str(simplify(parse_regex("()|aa*"))) == "a*"

    def test_reverse(self):
        r = parse_regex("ab(c|de)*")
        assert str(reverse(r)) == "(c|ed)*ba"

    def test_tree(self):
        lines = parse_regex("a|b").tree().splitlines()
        assert lines[0] == "Union" and len(lines) == 3

    @pytest.mark.parametrize("text", REGEXES)
    def test_accepts_matches_automata_lib(self, text):
        r = parse_regex(text)
        lib = ExtendedNFA.from_regex(text, input_symbols={"a", "b"})
        for w in all_words(max_length=5):
            assert r.accepts(w) == lib.accepts(w)


# -- items 49-50: Brzozowski derivatives ------------------------------------ #
class TestDerivatives:
    def test_derivative(self):
        r = parse_regex("ab|ac*")
        assert str(derivative(r, "a")) == "b|c*"
        assert derivative(r, "b") == EMPTY

    def test_derivative_word(self):
        r = parse_regex("(ab)*")
        assert r.derivative_word("ab") == r.simplify()

    @pytest.mark.parametrize("text", REGEXES)
    def test_brzozowski_automaton(self, text):
        dfa = brzozowski_dfa(parse_regex(text), {"a", "b"})
        assert same_language(dfa, ExtendedNFA.from_regex(text, input_symbols={"a", "b"}))

    def test_brzozowski_states_are_residuals(self):
        dfa = brzozowski_dfa(parse_regex("(ab)*"), {"a", "b"})
        assert sorted(dfa.states) == ["(ab)*", "b(ab)*", "∅"]


# -- items 51-52: Thompson, positions, NFA → DFA ---------------------------- #
class TestConstructions:
    @pytest.mark.parametrize("text", REGEXES)
    def test_thompson(self, text):
        n = thompson(text, {"a", "b"})
        assert isinstance(n, ExtendedNFA)
        assert same_language(n, ExtendedNFA.from_regex(text, input_symbols={"a", "b"}))
        assert same_language(ExtendedNFA.from_regex_thompson(text, {"a", "b"}), n)

    def test_thompson_shape(self):
        n = thompson("a", {"a"})
        assert len(n.states) == 2 and len(n.final_states) == 1

    @pytest.mark.parametrize("text", REGEXES)
    def test_positions_and_glushkov(self, text):
        r = parse_regex(text)
        ref = ExtendedNFA.from_regex(text, input_symbols={"a", "b"})
        assert same_language(r.to_glushkov_nfa(), ref)
        assert same_language(r.to_dfa({"a", "b"}, method="positions"), ref)
        assert same_language(r.to_dfa({"a", "b"}), ref)

    def test_followpos_table(self):
        p = PositionAnalysis(parse_regex("(a|b)*abb"))
        assert p.firstpos == {1, 2, 3}
        assert p.followpos[1] == {1, 2, 3}
        assert p.followpos[3] == {4}
        assert "followpos" in p.table()

    def test_glushkov_has_no_epsilon(self):
        g = parse_regex("(a|b)*a").to_glushkov_nfa()
        assert all(sym != "" for _, _, sym in g.iter_transitions())
        assert len(g.states) == 4  # positions + initial state

    def test_dfa_from_regex_is_minimal(self):
        d = ExtendedDFA.from_regex("(a|b)*abb")
        assert d.is_minimal() and len(d.states) == 4


# -- items 39, 53: state elimination ---------------------------------------- #
class TestElimination:
    def test_normalize(self, d):
        g = d.normalize()
        assert g.initial_state not in {q for _, q, _ in g.iter_transitions()}
        assert len(g.final_states) == 1

    @pytest.mark.parametrize("dfa", random_dfas(15))
    def test_elimination_round_trip(self, dfa):
        regex = dfa.to_regex_elimination()
        assert ExtendedNFA.from_regex(regex, input_symbols={"a", "b"}).language_equals(dfa)

    def test_order_changes_expression_not_language(self, d):
        r1 = d.to_regex_elimination(["0", "1", "2"])
        r2 = d.to_regex_elimination(["2", "1", "0"])
        for r in (r1, r2):
            assert ExtendedNFA.from_regex(r, input_symbols={"a", "b"}).language_equals(d)

    def test_steps_log(self, d):
        assert "Eliminat" in d.elimination_steps() or "elimin" in d.elimination_steps()

    def test_empty_language(self, empty_dfa):
        assert parse_regex(empty_dfa.to_regex_elimination()) == EMPTY

    def test_lib_gnfa(self, d):
        assert ExtendedNFA.from_regex(d.to_regex(), input_symbols={"a", "b"}).language_equals(d)
        assert isinstance(d.to_gnfa(), ExtendedGNFA)

    def test_optimum(self, d):
        best = d.best_regex()
        assert len(best) <= len(d.to_regex_elimination())
        assert ExtendedNFA.from_regex(best, input_symbols={"a", "b"}).language_equals(d)
        for r in (d.to_regex_optimum(), d.to_regex_arden_optimum()):
            assert ExtendedNFA.from_regex(r, input_symbols={"a", "b"}).language_equals(d)


# -- items 54, 57-58: Arden and systems of equations ------------------------- #
class TestArden:
    def test_arden_lemma(self):
        assert str(arden("a", "b")) == "a*b"
        assert str(arden("a|b", "()")) == "(a|b)*"

    def test_system_from_automaton(self, d):
        system = d.equations()
        assert len(system.equations) == 3
        assert "X0 = " in str(system)

    def test_hand_written_system(self):
        # X = aX + bY, Y = bY + ε   =>   X = a*bb*
        system = LinearSystem([
            Equation("X", {"X": symbol("a"), "Y": symbol("b")}, EMPTY),
            Equation("Y", {"Y": symbol("b")}, EPS),
        ], target="X")
        solution = system.solve()
        assert ExtendedNFA.from_regex(str(solution["X"])).language_equals(
            ExtendedNFA.from_regex("a*bb*"))

    def test_steps(self, d):
        _, steps = d.equations().solve_with_steps()
        assert any("Arden" in s for s in steps)
        assert "Arden" in d.arden_steps()

    @pytest.mark.parametrize("nfa", random_nfas(15))
    def test_arden_round_trip(self, nfa):
        regex = nfa.to_regex_arden()
        if nfa.is_empty():
            assert regex == "∅"
            return
        assert ExtendedNFA.from_regex(regex, input_symbols={"a", "b"}).language_equals(nfa)


# -- items 40-41: exports ----------------------------------------------------- #
class TestExports:
    def test_dot(self, d, n):
        dot = d.dot()
        assert dot.startswith("digraph") and "doublecircle" in dot and "__start" in dot
        assert 'label="ε"' in n.dot()

    def test_dot_highlight(self, d):
        dot = d.dot(highlight_states={"1"}, highlight_edges={("0", "1")})
        assert "#ffd54f" in dot and "#e65100" in dot

    def test_tikz_and_latex(self, d):
        tikz = d.tikz()
        assert "\\begin{tikzpicture}" in tikz and "initial" in tikz and "accepting" in tikz
        assert d.latex().startswith("\\documentclass")

    def test_svg(self, d, tmp_path):
        svg = d.svg(tmp_path / "d.svg")
        assert "<svg" in svg and (tmp_path / "d.svg").exists()

    def test_png_pdf(self, d, tmp_path):
        assert d.png()[:4] == b"\x89PNG"
        assert d.pdf(tmp_path / "d.pdf")[:4] == b"%PDF"

    def test_animation(self, d, tmp_path):
        html = d.animate("aab", tmp_path / "anim.html")
        assert html.startswith("<!DOCTYPE html>") and "<svg" in html
        assert (tmp_path / "anim.html").exists()

    def test_repr_mimebundle(self, d):
        bundle = d._repr_mimebundle_()
        assert "image/svg+xml" in bundle or "text/plain" in bundle
