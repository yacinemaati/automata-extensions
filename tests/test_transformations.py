"""Level 1, items 15-16, 20-22, 33-38: runs, completion, complement,
determinisation, epsilon closure and removal, reverse, universality."""

import pytest
from conftest import all_words, random_dfas, random_nfas, same_language

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


# -- items 15-16: recognition and traces ----------------------------------- #
class TestRuns:
    def test_accepts(self, d, n):
        assert d.accepts("") and d.accepts("aaa") and d.accepts("babaab")
        assert not d.accepts("a")
        assert n.accepts("") and n.accepts("ab") and n.accepts("aaa")
        assert not n.accepts("ba")

    def test_accepts_unknown_symbol(self, d):
        assert not d.accepts("c")

    def test_run_string(self, d):
        assert str(d.run("aab")) == "0 → 1 → 2 → 2 → reject"
        assert str(d.run("aaa")) == "0 → 1 → 2 → 0 → accept"

    def test_run_blocked(self, partial_dfa):
        r = partial_dfa.run("ba")
        assert not r.accepted and "⊥" in str(r)

    def test_run_unknown_symbol_raises(self, d):
        with pytest.raises(ValueError):
            d.run("abc")

    def test_run_nfa_sets(self, n):
        r = n.run("a")
        assert r.accepted and not r.deterministic
        assert r.steps[0].states == {"p", "r"}  # epsilon closure of p
        assert r.steps[1].states == {"p", "q", "r"}

    def test_trace(self, d):
        assert d.trace("ab") == [("0", "a", "1"), ("1", "b", "1")]
        assert d.execution_trace("ab") == [("0", "a", "1"), ("1", "b", "1")]

    def test_trace_table(self, d):
        table = d.run("ab").table()
        assert table.splitlines()[-1] == "=> reject"

    def test_accepting_path_nfa(self, n):
        path = n.accepting_path("ab")
        assert path[0][0] == "p" and path[-1][2] == "q"
        assert "".join(sym for _, sym, _ in path) == "ab"
        assert n.accepting_path("ba") is None

    def test_agrees_with_automata_lib(self, d, n):
        for w in all_words(max_length=5):
            assert d.accepts(w) == d.accepts_input(w)
            assert n.accepts(w) == n.accepts_input(w)


# -- items 20-22: completion and complement -------------------------------- #
class TestCompletion:
    def test_is_complete(self, d, partial_dfa, n):
        assert d.is_complete()
        assert not partial_dfa.is_complete()
        assert not n.is_complete()

    def test_complete_adds_sink(self, partial_dfa):
        c = partial_dfa.complete()
        assert c.is_complete() and len(c.states) == 3 and "⊥" in c.states
        assert same_language(c, partial_dfa)

    def test_complete_custom_sink_name(self, partial_dfa):
        assert "puits" in partial_dfa.complete(sink="puits").states

    def test_complete_already_complete(self, d):
        assert d.complete().states == d.states

    def test_sink_name_collision(self):
        a = ExtendedDFA(states={"⊥", 1}, input_symbols={"a", "b"},
                        transitions={"⊥": {"a": 1}, 1: {"b": 1}},
                        initial_state="⊥", final_states={1}, allow_partial=True)
        c = a.complete()
        assert len(c.states) == 3 and c.is_complete()

    def test_complement(self, d, partial_dfa, n, empty_dfa):
        for a in (d, partial_dfa, n, empty_dfa):
            c = a.complement()
            assert all(a.accepts(w) != c.accepts(w) for w in all_words(max_length=5))

    def test_complement_options(self, d):
        assert len(d.complement(minify=True).states) == len(d.complement().states)
        assert d.complement(retain_names=True, minify=True).states == {"0", "1", "2"}

    def test_complement_of_empty_is_universal(self, empty_dfa):
        assert empty_dfa.complement().is_universal()

    def test_universal(self, single_state, d):
        assert single_state.is_universal()
        assert not d.is_universal()


# -- items 33-37: determinism, epsilon, determinisation, reverse ----------- #
class TestDeterminisation:
    def test_is_deterministic(self, d, n, partial_dfa):
        assert d.is_deterministic() and partial_dfa.is_deterministic()
        assert not n.is_deterministic()
        det = ExtendedNFA(states={0, 1}, input_symbols={"a"}, transitions={0: {"a": {1}}},
                          initial_state=0, final_states={1})
        assert det.is_deterministic()

    def test_epsilon_closure(self, n):
        assert n.epsilon_closure("p") == {"p", "r"}
        assert n.epsilon_closure({"q"}) == {"q"}
        assert n.epsilon_closure(["p", "q"]) == {"p", "q", "r"}

    def test_epsilon_closure_chain(self):
        a = ExtendedNFA(states={0, 1, 2}, input_symbols={"a"},
                        transitions={0: {"": {1}}, 1: {"": {2}}, 2: {"": {0}}},
                        initial_state=0, final_states={2})
        assert a.epsilon_closure(0) == {0, 1, 2}

    def test_determinize(self, n):
        dfa = n.determinize()
        assert isinstance(dfa, ExtendedDFA)
        assert dfa.initial_state == frozenset({"p", "r"})
        assert same_language(dfa, n)
        assert n.to_dfa().states == dfa.states

    def test_determinize_complete(self, n):
        assert n.determinize(complete=True).is_complete()

    def test_determinize_dfa_is_copy(self, d):
        assert d.determinize().states == d.states

    def test_remove_epsilon(self, n):
        m = n.remove_epsilon_transitions()
        assert all(a != "" for _, _, a in m.iter_transitions())
        assert same_language(m, n)
        assert m.states == n.states

    def test_reverse(self, d, n, with_sink):
        for a in (d, n, with_sink):
            r = a.reverse()
            assert all(r.accepts(w[::-1]) == a.accepts(w) for w in all_words(max_length=5))

    def test_reverse_twice(self, n):
        assert n.reverse().reverse().language_equals(n)

    def test_rename_states(self, n):
        r = n.determinize().rename_states()
        assert r.initial_state == "q0"
        assert all(isinstance(q, str) and q.startswith("q") for q in r.states)
        custom = ExtendedDFA.from_regex("ab").rename_states({"q0": "start"})
        assert custom.initial_state == "start"

    @pytest.mark.parametrize("nfa", random_nfas(30))
    def test_random_determinize_matches_lib(self, nfa):
        assert nfa.determinize().language_equals(ExtendedDFA.from_nfa(nfa))
        assert same_language(nfa.determinize(), nfa, max_length=5)
        assert same_language(nfa.remove_epsilon_transitions(), nfa, max_length=5)

    @pytest.mark.parametrize("dfa", random_dfas(20, complete=False))
    def test_random_complement_matches_lib(self, dfa):
        from automata.fa.dfa import DFA

        lib = DFA.complement(dfa.complete())  # automata-lib's own algorithm
        assert dfa.complement().language_equals(lib)
