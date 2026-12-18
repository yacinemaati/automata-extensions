"""Level 1, items 1-19: traversals, accessibility, SCC, cycles, emptiness."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


# -- items 1-2: DFS / BFS ------------------------------------------------- #
class TestTraversals:
    def test_dfs_iterative_and_recursive_agree(self, d, with_inaccessible, two_components):
        for a in (d, with_inaccessible, two_components):
            assert a.dfs() == a.dfs(recursive=True)

    def test_dfs_preorder(self, two_components):
        assert two_components.dfs() == [0, 1, 2, 3]

    def test_bfs_order_and_levels(self, with_sink):
        assert with_sink.bfs() == ["i", "a", "x", "ab"]
        assert with_sink.bfs_levels() == {"i": 0, "a": 1, "x": 1, "ab": 2}

    def test_traversal_from_another_state(self, with_inaccessible):
        assert set(with_inaccessible.bfs(3)) == {0, 1, 2, 3, 4}
        assert with_inaccessible.dfs(2) == [2]

    def test_single_state(self, single_state):
        assert single_state.dfs() == ["s"] == single_state.bfs()

    def test_unknown_state(self, d):
        with pytest.raises(ValueError):
            d.bfs("nope")

    def test_nfa_with_epsilon(self, n):
        assert set(n.dfs()) == {"p", "q", "r"}


# -- items 17-19: neighbourhoods and sub-automata --------------------------- #
class TestNeighbourhood:
    def test_successors_predecessors(self, d):
        assert d.successor_states("1") == {"1", "2"}
        assert d.predecessor_states("1") == {"0", "1"}
        assert d.predecessors_graph("1") == {"0", "1"}
        assert d.successors_graph("1") == {"1", "2"}

    def test_transitive_predecessors(self, two_components):
        assert two_components.predecessor_states(3, transitive=True) == {0, 1, 2, 3}
        assert two_components.predecessor_states(0, transitive=True) == {0, 1}

    def test_reachable_states(self, with_inaccessible):
        assert with_inaccessible.reachable_states(0) == {0, 1, 2}
        assert with_inaccessible.reachable_states(2) == {2}

    def test_induced_subautomaton(self, with_inaccessible):
        sub = with_inaccessible.induced_subautomaton({0, 1, 2})
        assert isinstance(sub, ExtendedDFA)
        assert sub.states == {0, 1, 2}
        assert sub.accepts("aa") and not sub.accepts("b")

    def test_induced_subautomaton_needs_initial_state(self, d):
        with pytest.raises(ValueError):
            d.induced_subautomaton({"1", "2"})


# -- items 3-9: accessibility, trim ---------------------------------------- #
class TestAccessibility:
    def test_accessible(self, with_inaccessible):
        assert with_inaccessible.accessible_states() == {0, 1, 2}
        assert not with_inaccessible.is_accessible(3)

    def test_coaccessible(self, with_sink, with_inaccessible):
        assert with_sink.coaccessible_states() == {"i", "a", "ab"}
        assert with_inaccessible.coaccessible_states() == {0, 1, 2, 3, 4}

    def test_useful_and_trim(self, with_sink, with_inaccessible):
        assert with_sink.useful_states() == {"i", "a", "ab"}
        assert not with_sink.is_trim()
        t = with_sink.trim()
        assert t.is_trim() and t.states == {"i", "a", "ab"}
        assert t.accepts("ab") and not t.accepts("abb")
        assert with_inaccessible.trim().states == {0, 1, 2}

    def test_trim_of_empty_language(self, empty_dfa):
        t = empty_dfa.trim()
        assert t.states == {0} and t.is_empty()

    def test_trim_keeps_already_trim(self, d):
        assert d.is_trim() and d.trim().states == d.states

    def test_trim_is_immutable(self, with_sink):
        before = set(with_sink.states)
        with_sink.trim()
        assert set(with_sink.states) == before

    def test_trim_nfa(self, n):
        assert n.is_trim()


# -- items 10-12: SCC and cycles ------------------------------------------- #
class TestSCC:
    @pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
    def test_components(self, two_components, algorithm):
        comps = two_components.strongly_connected_components(algorithm)
        assert sorted(map(sorted, comps)) == [[0, 1], [2, 3]]

    @pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
    def test_singletons_and_inaccessible(self, with_sink, with_inaccessible, algorithm):
        assert len(with_sink.strongly_connected_components(algorithm)) == 4
        comps = with_inaccessible.strongly_connected_components(algorithm)
        assert frozenset({3, 4}) in comps  # unreachable states are included

    def test_tarjan_equals_kosaraju(self, d, n, with_inaccessible):
        for a in (d, n, with_inaccessible):
            t = set(a.strongly_connected_components("tarjan"))
            k = set(a.strongly_connected_components("kosaraju"))
            assert t == k

    def test_strongly_connected(self, d, two_components):
        assert d.is_strongly_connected()
        assert not two_components.is_strongly_connected()

    def test_unknown_algorithm(self, d):
        with pytest.raises(ValueError):
            d.strongly_connected_components("dijkstra")

    def test_cycles(self, with_sink, two_components):
        assert with_sink.has_cycle()  # the sink loops
        assert two_components.has_cycle_from(2)
        cycle = two_components.find_cycle(0)
        assert cycle[0] == cycle[-1]

    def test_acyclic(self):
        a = ExtendedDFA.from_regex("ab|b").trim()
        assert not a.has_cycle() and a.find_cycle() is None


# -- items 13-14: empty / infinite language -------------------------------- #
class TestEmptinessFiniteness:
    def test_empty(self, empty_dfa, d, with_inaccessible):
        assert empty_dfa.is_empty()
        assert not d.is_empty()
        # final state 4 is inaccessible but 2 is accessible
        assert not with_inaccessible.is_empty()

    def test_only_inaccessible_finals(self):
        a = ExtendedDFA(states={0, 1}, input_symbols={"a"}, transitions={0: {"a": 0}, 1: {"a": 1}},
                        initial_state=0, final_states={1})
        assert a.is_empty()

    def test_infinite(self, d, with_sink, single_state):
        assert d.is_infinite()
        assert with_sink.is_finite()  # the cycle is on the useless sink
        assert single_state.is_infinite()

    def test_finite_nfa_with_epsilon_cycle(self):
        # epsilon cycle p <-> q does not make the language infinite
        a = ExtendedNFA(states={"p", "q", "f"}, input_symbols={"a"},
                        transitions={"p": {"": {"q"}}, "q": {"": {"p"}, "a": {"f"}}},
                        initial_state="p", final_states={"f"})
        assert a.is_finite()

    def test_agrees_with_automata_lib(self, d, with_sink, empty_dfa):
        for a in (d, with_sink, empty_dfa):
            assert a.is_empty() == a.isempty()
            assert a.is_finite() == a.isfinite()
