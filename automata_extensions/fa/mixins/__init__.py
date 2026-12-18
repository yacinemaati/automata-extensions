"""
Mixins of the finite automata extension, grouped by *domain* (not by type
of automaton). Each mixin:

* has no ``__init__`` and stores no state (``__slots__ = ()``);
* is named ``SomethingMixin``;
* only relies on the attributes common to every ``FA``
  (``states``, ``input_symbols``, ``transitions`` through
  ``iter_transitions``, ``initial_state``, ``final_states``) and on the
  normalised view provided by :class:`CoreMixin`.
"""

from .accessibility import AccessibilityMixin
from .algebra import AlgebraMixin
from .animation import AnimationMixin
from .conversions import ConversionsMixin
from .core import CoreMixin
from .grammaire import GrammaireMixin
from .language_operations import LanguageOperationsMixin
from .minimization import MinimizationMixin
from .relations import RelationsMixin
from .scc import SCCMixin
from .simulation import SimulationMixin
from .transformation import TransformationMixin
from .traversal import TraversalMixin
from .visualisation import VisualisationMixin
from .words import WordsMixin

__all__ = [
    "AccessibilityMixin",
    "AlgebraMixin",
    "AnimationMixin",
    "ConversionsMixin",
    "CoreMixin",
    "GrammaireMixin",
    "LanguageOperationsMixin",
    "MinimizationMixin",
    "RelationsMixin",
    "SCCMixin",
    "SimulationMixin",
    "TransformationMixin",
    "TraversalMixin",
    "VisualisationMixin",
    "WordsMixin",
]
