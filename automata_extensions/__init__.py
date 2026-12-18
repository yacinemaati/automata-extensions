"""
automata_extensions — pedagogical extension of automata-lib 9.2.0.

Importing the package applies a fix for a bug of automata-lib on recent
Python versions (see :func:`automata_extensions.utils.patch_cached_method`).

Main entry points::

    from automata_extensions.fa import ExtendedDFA, ExtendedNFA, ExtendedGNFA
    from automata_extensions.regex import parse_regex
    from automata_extensions.grammar import Grammar
    from automata_extensions.equations import LinearSystem, arden
    from automata_extensions.pda import ExtendedNPDA
    from automata_extensions import Language, ExerciseGenerator
"""

from .utils.patches import patch_cached_method

patch_cached_method()

from .exercises import Exercise, ExerciseGenerator, random_dfa  # noqa: E402
from .fa import ExtendedDFA, ExtendedFA, ExtendedGNFA, ExtendedNFA  # noqa: E402
from .grammar import Grammar  # noqa: E402
from .language import Language  # noqa: E402
from .regex import parse_regex  # noqa: E402

__version__ = "1.0.0"

__all__ = [
    "Exercise",
    "ExerciseGenerator",
    "ExtendedDFA",
    "ExtendedFA",
    "ExtendedGNFA",
    "ExtendedNFA",
    "Grammar",
    "Language",
    "parse_regex",
    "random_dfa",
    "__version__",
]
