"""Level 1, items 23-32 and level 2 items 42-48: products, inclusion,
equality, isomorphism, prefix closure, minimisation, closure operations."""

import pytest
from automata.fa.dfa import DFA
from conftest import all_words, random_dfas, random_nfas, same_language

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


@pytest.fixture
def even_a():
    return ExtendedDFA.from_regex("(b*ab*a)*b*", input_symbols={"a", "b"})


@pytest.fixture
def ends_b():
    return ExtendedDFA.from_regex("(a|b)*b", input_symbols={"a", "b"})


# -- items 23, 42-44: lazy product ----------------------------------------- #
class TestProduct:
    @pytest.mark.parametrize("operation, rule", [
        ("intersection", lambda x, y: x and y),
        ("union", lambda x, y: x or y),
        ("difference", lambda x, y: x and not y),
        ("symmetric_difference", lambda x, y: x != y),
    ])
    def test_operations(self, even_a, ends_b, operation, rule):
        p = even_a.product(ends_b, operation)
        for w in all_words(max_length=6):
            assert p.accepts(w) == rule(even_a.accepts(w), ends_b.accepts(w))

    def test_lazy(self, d):
        # only accessible pairs are built: |Q|·|Q| at most, here 3 (diagonal)
        assert len(d.product(d).states) == 3

    def test_custom_rules(self, d):
        p = d.product(d, is_final=lambda s1, s2: s1 == s2)
        assert p.is_universal()
        q = d.product(d, lambda x, y: not x and not y)
        assert q.accepts("a") and not q.accepts("")

    def test_unknown_operation(self, d):
        with pytest.raises(ValueError):
            d.product(d, "xor")

    def test_different_alphabets(self):
        a = ExtendedDFA.from_regex("a*", input_symbols={"a"})
        b = ExtendedDFA.from_regex("b", input_symbols={"b"})
        u = a.product(b, "union")
        assert u.accepts("aaa") and u.accepts("b") and not u.accepts("ab")

    def test_with_nfa_and_partial(self, n, partial_dfa):
        p = n.product(partial_dfa, "intersection")
        for w in all_words(max_length=5):
            assert p.accepts(w) == (n.accepts(w) and partial_dfa.accepts(w))

    def test_plain_automata_lib_operand(self, d):
        plain = DFA(states={0}, input_symbols={"a", "b"}, transitions={0: {"a": 0, "b": 0}},
                    initial_state=0, final_states={0})
        assert d.language_subset(plain)

    def test_matches_automata_lib(self, even_a, ends_b):
        assert even_a.product(ends_b, "union").language_equals(DFA.union(even_a, ends_b))
        assert even_a.product(ends_b).language_equals(DFA.intersection(even_a, ends_b))
        assert even_a.product(ends_b, "difference").language_equals(
            DFA.difference(even_a, ends_b))


# -- items 24-26: inclusion, equality, isomorphism ------------------------- #
class TestRelations:
    def test_inclusion(self, d, single_state, empty_dfa):
        assert d.language_subset(single_state)
        assert not single_state.language_subset(d)
        assert empty_dfa.language_subset(d)
        assert d.is_included_in(single_state) and single_state.language_superset(d)

    def test_equality(self, d, with_inaccessible):
        assert d.language_equals(d.minimize())
        assert with_inaccessible.is_equivalent(with_inaccessible.trim())
        assert not d.is_equivalent(d.complement())

    def test_disjoint(self, d):
        assert d.language_disjoint(d.complement())
        assert not d.language_disjoint(d)

    def test_distinguishing_word(self, d, n):
        assert d.distinguishing_word(d.minimize()) is None
        w = d.distinguishing_word(d.complement())
        assert w == ""
        w = n.distinguishing_word(d)
        assert n.accepts(w) != d.accepts(w)

    def test_distinguishing_word_is_shortest(self):
        a = ExtendedDFA.from_regex("(a|b)*")
        b = ExtendedDFA.from_regex("(a|b)*|aab|aaab")  # same
        c = ExtendedDFA.from_regex("ε|a|b|(a|b)(a|b)|(a|b)(a|b)(a|b)".replace("ε", "()"))
        assert a.distinguishing_word(b) is None
        assert len(a.distinguishing_word(c)) == 4

    def test_isomorphism(self, d):
        renamed = d.rename_states({"0": "x", "1": "y", "2": "z"})
        assert d.find_isomorphism(renamed) == {"0": "x", "1": "y", "2": "z"}
        assert d.is_isomorphic_to(d.minimize(keep_original_names=True))

    def test_not_isomorphic_but_equivalent(self, d):
        big = ExtendedDFA(states={0, 1, 2, 3, 4, 5}, input_symbols={"a", "b"},
                          transitions={i: {"a": (i + 1) % 6, "b": i} for i in range(6)},
                          initial_state=0, final_states={0, 3})
        assert big.is_equivalent(d) and not big.is_isomorphic(d)

    def test_isomorphism_nfa(self, n):
        assert n.is_isomorphic(n.rename_states(prefix="s"))
        assert not n.is_isomorphic(n.remove_epsilon_transitions())


# -- items 27-28: prefix closure -------------------------------------------- #
class TestPrefix:
    def test_is_prefix_closed(self, d):
        assert ExtendedDFA.from_regex("a*b?").is_prefix_closed()
        assert not d.is_prefix_closed()

    def test_prefix_closed_sublanguage(self, d):
        p = d.prefix_closed_sublanguage()
        assert p.is_prefix_closed() and p.accepts("") and p.accepts("bbb")
        assert not p.accepts("aaa")  # its prefix 'a' is not in L
        assert p.language_subset(d)

    def test_prefix_closed_sublanguage_empty(self):
        a = ExtendedDFA.from_regex("ab")  # ε ∉ L: largest prefix-closed part is ∅
        assert a.prefix_closed_sublanguage().is_empty()


# -- items 29-32: minimisation --------------------------------------------- #
class TestMinimization:
    def test_distinguishable(self, d):
        assert len(d.distinguishable_states()) == 3
        table = d.pair_table()
        assert "=" not in table

    def test_equivalent_pairs(self):
        a = ExtendedDFA(states={0, 1, 2, 3}, input_symbols={"a"},
                        transitions={0: {"a": 1}, 1: {"a": 2}, 2: {"a": 3}, 3: {"a": 0}},
                        initial_state=0, final_states={0, 2})
        assert frozenset({0, 2}) not in a.distinguishable_states()
        assert sorted(map(sorted, a.equivalence_classes())) == [[0, 2], [1, 3]]
        assert len(a.minimize().states) == 2 and not a.is_minimal()

    def test_refinement_steps(self, d):
        steps = d.refinement_steps()
        assert len(steps[0]) == 2 and len(steps[-1]) == 3

    def test_is_minimal(self, d, n, with_inaccessible, with_sink):
        assert d.is_minimal()
        assert not with_inaccessible.is_minimal()  # inaccessible states
        assert with_sink.is_minimal()  # complete minimal DFA keeps its sink
        assert not n.is_minimal()  # not deterministic

    def test_minimize_partial_keeps_partial(self, partial_dfa):
        m = partial_dfa.minimize()
        assert not m.is_complete() and len(m.states) == 2

    def test_minimize_keep_names(self, with_inaccessible):
        m = with_inaccessible.minimize(keep_original_names=True)
        assert m.states <= with_inaccessible.states

    def test_minimize_empty_and_single(self, empty_dfa, single_state):
        assert len(empty_dfa.minimize().states) == 1
        assert len(single_state.minimize().states) == 1

    def test_minimize_nfa(self, n):
        m = n.minimize()
        assert isinstance(m, ExtendedDFA) and m.is_equivalent(n)

    def test_brzozowski(self, d, n):
        assert d.brzozowski_minimize().is_isomorphic(d.minimize().rename_states())
        assert len(n.brzozowski_minimize().states) == len(n.minimize().states)

    @pytest.mark.parametrize("dfa", random_dfas(30))
    def test_random_matches_automata_lib_minify(self, dfa):
        mine = dfa.minimize()
        lib = DFA.minify(dfa)
        assert len(mine.states) == len(lib.states)
        assert mine.language_equals(dfa) and mine.is_minimal()

    @pytest.mark.parametrize("nfa", random_nfas(20))
    def test_random_brzozowski(self, nfa):
        b = nfa.brzozowski_minimize()
        assert b.language_equals(nfa)
        if not b.is_empty():
            assert b.complete().is_minimal()  # Brzozowski's theorem


# -- items 45-48: concatenation, star, quotients ----------------------------- #
class TestClosure:
    def test_epsilon_union(self, d, n):
        u = d.epsilon_union(n)
        for w in all_words(max_length=5):
            assert u.accepts(w) == (d.accepts(w) or n.accepts(w))

    def test_concatenation(self):
        a, b = ExtendedDFA.from_regex("a+"), ExtendedDFA.from_regex("b|ab")
        c = a.concatenation(b)
        assert c.accepts("ab") and c.accepts("aab") and not c.accepts("b")
        assert same_language(c, ExtendedNFA.from_regex("a+(b|ab)"))

    def test_star(self):
        s = ExtendedDFA.from_regex("ab").star()
        assert s.accepts("") and s.accepts("abab") and not s.accepts("aba")

    def test_star_of_empty_language(self, empty_dfa):
        s = empty_dfa.star()
        assert s.accepts("") and not s.accepts("a")

    def test_left_quotient(self, d):
        q = d.left_quotient_word("a")  # words w such that aw ∈ L
        assert q.accepts("aa") and not q.accepts("a")
        assert d.left_quotient_word("aaa").language_equals(d)

    def test_left_quotient_blocked(self, partial_dfa):
        assert partial_dfa.left_quotient_word("b").is_empty()

    def test_left_quotient_nfa(self, n):
        q = n.left_quotient_word("a")
        for w in all_words(max_length=4):
            assert q.accepts(w) == n.accepts("a" + w)

    def test_right_quotient(self, d, n):
        for a in (d, n):
            q = a.right_quotient_word("ab")
            for w in all_words(max_length=4):
                assert q.accepts(w) == a.accepts(w + "ab")

    def test_matches_automata_lib_operations(self):
        a = ExtendedNFA.from_regex("a(a|b)*")
        b = ExtendedNFA.from_regex("b*")
        assert a.concatenation(b).language_equals(a.concatenate(b))
        assert a.star().language_equals(a.kleene_star())
        assert a.epsilon_union(b).language_equals(a.union(b))
