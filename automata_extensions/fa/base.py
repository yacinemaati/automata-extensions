"""
ExtendedFA: the common layer of every extended finite automaton.

Architecture (project statement, §3.2 and §5)::

    ExtendedFA(<all the mixins>, FA)        ← 95 % of the algorithms
      ├── ExtendedDFA(ExtendedFA, DFA)
      ├── ExtendedNFA(ExtendedFA, NFA)
      └── ExtendedGNFA(ExtendedFA, GNFA)

The mixins are placed **before** ``FA`` in the bases, so their methods take
priority in the MRO; automata-lib's own classes are never modified.
"""

from __future__ import annotations

from automata.fa.fa import FA

from .mixins import (
    AccessibilityMixin,
    AlgebraMixin,
    AnimationMixin,
    ConversionsMixin,
    CoreMixin,
    GrammaireMixin,
    LanguageOperationsMixin,
    MinimizationMixin,
    RelationsMixin,
    SCCMixin,
    SimulationMixin,
    TransformationMixin,
    TraversalMixin,
    VisualisationMixin,
    WordsMixin,
)


class ExtendedFA(
    AccessibilityMixin,
    SCCMixin,
    SimulationMixin,
    TransformationMixin,
    MinimizationMixin,
    RelationsMixin,
    LanguageOperationsMixin,
    ConversionsMixin,
    GrammaireMixin,
    AlgebraMixin,
    WordsMixin,
    VisualisationMixin,
    AnimationMixin,
    TraversalMixin,
    CoreMixin,
    FA,
):
    """
    Abstract base of the extended finite automata (never instantiated
    directly: use :class:`ExtendedDFA`, :class:`ExtendedNFA` or
    :class:`ExtendedGNFA`).
    """

    __slots__ = ()
