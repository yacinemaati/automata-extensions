"""
Runtime fix for a bug in ``cached_method``, a dependency of automata-lib.

The bug
-------
automata-lib decorates some methods (``DFA.isempty``, ``DFA.isfinite``, ...)
with ``cached_method``. Its ``__get__`` returns a callable that only holds a
*weak* reference to the automaton. On a temporary object such as
``(d1 - d2).isempty()`` nothing else keeps the automaton alive, so it may be
garbage collected between the attribute lookup and the call, and the call
fails with ``RuntimeError: Bound object has been garbage collected``.

The fix
-------
We wrap ``cached_method.__get__`` so that the returned callable keeps a
*strong* reference to the instance for as long as the callable itself exists
(i.e. during the call). The per-instance cache is left untouched: it still
uses a weak reference, so no reference cycle is introduced.

The automata-lib source files are never modified (project constraint).
"""

from __future__ import annotations

import functools
from typing import Any, Callable

_PATCH_FLAG = "_automata_extensions_patched"


def patch_cached_method() -> bool:
    """
    Install the fix on ``cached_method.cached_method`` (idempotent).

    Returns
    -------
    bool
        ``True`` if the patch was installed by this call, ``False`` if it was
        already active (or if ``cached_method`` is not installed).

    Complexity
    ----------
    O(1).

    Examples
    --------
    >>> import automata_extensions          # applies the patch on import
    >>> from automata_extensions.utils.patches import patch_cached_method
    >>> patch_cached_method()               # already active
    False
    """
    try:
        import cached_method as module
    except ImportError:  # pragma: no cover - dependency of automata-lib
        return False

    descriptor = module.cached_method
    if getattr(descriptor, _PATCH_FLAG, False):
        return False

    original_get = descriptor.__get__

    def __get__(self: Any, instance: Any, owner: Any = None) -> Callable:
        method = original_get(self, instance, owner)
        if instance is None:
            return method

        @functools.wraps(method)
        def strongly_bound(*args: Any, **kwargs: Any) -> Any:
            return method(*args, **kwargs)

        # strong reference: ``instance`` stays alive as long as the bound
        # method object returned to the caller (the original keeps a weak one)
        strongly_bound.__self__ = instance  # type: ignore[attr-defined]

        if hasattr(method, "cache_clear"):
            strongly_bound.cache_clear = method.cache_clear  # type: ignore
        return strongly_bound

    descriptor.__get__ = __get__
    setattr(descriptor, _PATCH_FLAG, True)
    return True
