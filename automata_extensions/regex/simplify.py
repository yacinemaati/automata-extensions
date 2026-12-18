"""
Algebraic simplification of regular expressions.

The expression is rebuilt bottom-up with the smart constructors
(:func:`union`, :func:`concat`, :func:`star`), then a few classical
identities of Kleene algebra are applied until nothing changes:

=========================  ======================
rule                       justification
=========================  ======================
``r* r*  → r*``            idempotence of star
``(r*)*  → r*``            idempotence of star
``(ε|r)* → r*``            ε is useless under a star
``ε | r r* → r*``          definition of the star
``ε | r* r → r*``          idem
``r | r* → r*``            r ⊆ r*
``(r*|s*)* → (r|s)*``      stars inside a star
``r r* | ε``  (as above)
=========================  ======================
"""

from __future__ import annotations

from .ast import EPS, Concat, Regex, Star, Union, concat, star, union


def _simplify_union(node: Union) -> Regex:
    members = list(node.items)
    # r | r*  ->  r*
    stars = {m.inner for m in members if isinstance(m, Star)}
    members = [m for m in members if m not in stars]
    # ε | r r*  ->  r*   and   ε | r* r -> r*
    if EPS in members:
        for m in list(members):
            if isinstance(m, Concat) and len(m.items) == 2:
                left, right = m.items
                if isinstance(right, Star) and right.inner == left:
                    members.remove(m)
                    members.remove(EPS)
                    members.append(right)
                    break
                if isinstance(left, Star) and left.inner == right:
                    members.remove(m)
                    members.remove(EPS)
                    members.append(left)
                    break
    return union(*members)


def _simplify_concat(node: Concat) -> Regex:
    items = []
    for item in node.items:
        # r* r*  ->  r*
        if items and isinstance(item, Star) and items[-1] == item:
            continue
        items.append(item)
    return concat(*items)


def _simplify_star(node: Star) -> Regex:
    inner = node.inner
    # (r*|s*)*  ->  (r|s)*
    if isinstance(inner, Union):
        inner = union(*(m.inner if isinstance(m, Star) else m for m in inner.items))
    return star(inner)


def _once(r: Regex) -> Regex:
    if isinstance(r, Union):
        return _simplify_union(Union(tuple(_once(m) for m in r.items)))
    if isinstance(r, Concat):
        rebuilt = concat(*(_once(m) for m in r.items))
        return _simplify_concat(rebuilt) if isinstance(rebuilt, Concat) else rebuilt
    if isinstance(r, Star):
        rebuilt = star(_once(r.inner))
        return _simplify_star(rebuilt) if isinstance(rebuilt, Star) else rebuilt
    return r


def simplify(r: Regex) -> Regex:
    """
    Simplify ``r`` until a fixed point is reached.

    Complexity
    ----------
    O(k · |r|²) where k is the (small) number of passes.

    Examples
    --------
    >>> from automata_extensions.regex import parse_regex
    >>> str(simplify(parse_regex('()|aa*')))
    'a*'
    >>> str(simplify(parse_regex('(a*|b*)*')))
    '(a|b)*'
    """
    previous = None
    current = r
    while current != previous:
        previous, current = current, _once(current)
    return current
