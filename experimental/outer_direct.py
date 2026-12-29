"""External Y arithmetic audit. Uses only native columns, exact splitting, and finite CNFs.
No invocation of normalize(), no choice-based ordinal isomorphism. See OUTER_ARITHMETIC.md.
"""

from functools import lru_cache
from itertools import chain, pairwise

from full import normal_y as raw
from full import weak_y as w
from full.template_y_weak_epsilon import Atom, compare_cnf, leaves, valid_cnf

L = w.extend((), 0, 0)
B = w.extend((), 1, 0)


def pieces(a):
    return (a,) if isinstance(a, Atom) else a


def normal(items):
    """Sum of powers whose exponents are given in arbitrary order."""
    stack = []
    for t in items:
        while stack and compare_cnf(stack[-1], t) < 0:
            stack.pop()
        stack.append(t)
    return stack[0] if len(stack) == 1 and isinstance(stack[0], Atom) else tuple(stack)


def add(a, b):
    return normal(pieces(a) + pieces(b))


def chunks(t, v, offset=0):
    cuts = [i for i in range(offset, len(t)) if t[i] == v] + [len(t)]
    return tuple(t[i:j] for i, j in pairwise(cuts))


@lru_cache(maxsize=32768)
def split_high(a):
    """Only a single component with no 2. A full root split with no old low suffix."""
    assert a[:1] == (1,) and min(a[1:], default=3) > 2
    if len(a) == 1:
        return a
    A, P = w.packed(a, False)
    return w.decode(raw._split_block(A, P, 0, L, len(A) - 1))


@lru_cache(maxsize=32768)
def strong(e):
    """Read a standard epsilon component as the corresponding relative strong word."""
    if 2 in e:
        return (1,) + e[e.index(2) :]
    return split_high(e)


@lru_cache(maxsize=32768)
def crown_primitive(t):
    """Relative 1,2,>2,...,>2. Its logarithm is an additive principal ordinal."""
    assert t[:2] == (1, 2) and min(t[2:], default=3) > 2
    if len(t) == 2:
        return t
    A = w.encode(t, check=False)
    source = [()]
    for j, c in enumerate(A[2:], 2):
        if t[j] <= 4:
            return w.decode(tuple(source)) + t[1:]
        p = max(i for i, h in enumerate(c) if h)
        if c[p] == L:
            u = w.decode(tuple(source))
            v = u + (u[p - 1] + 1,)
            return v if j + 1 == len(t) and t[j] == t[p] + 1 else v + t[1:]
        source.append(tuple(w.moved(h, 1, -1) for h in c[1:]))
    v = w.decode(tuple(source))
    return v if w.peak(A[-1]) > B else v + t[1:]


def crown(t):
    """Normalize a relative single thin component, including repeated root-2 blocks."""
    if t == (1,):
        return t
    b = chunks(t, 2)
    return crown_primitive((1,) + b[0]) + tuple(chain.from_iterable(b[1:]))


@lru_cache(maxsize=32768)
def thin_log(t):
    """Return the expression v such that the relative thin t represents ω^v."""
    out = []
    assert t == (1,) or t[:2] == (1, 2)
    for b in chunks(t, 2):
        h = b.index(3) if 3 in b else len(b)
        high = (1,) + b[:h]
        a = () if len(high) == 2 else Atom(crown_primitive(high))
        u = (1,) + tuple(x - 1 for x in b[h:])
        beta = thin_log(u)
        out.append(add(a, beta))
    assert all(compare_cnf(x, y) >= 0 for x, y in pairwise(out))
    return normal(out)


@lru_cache(maxsize=32768)
def single_log(x):
    """Standard single Y. A provisional high prefix before the first 2 may be absorbed."""
    assert x[:1] == (1,) and 1 not in x[1:]
    j = x.index(2) if 2 in x else len(x)
    a = () if j == 1 else Atom(x[:j])
    b = thin_log((1,) + x[j:])
    return add(a, b)


def cnf(y):
    return normal(single_log(x) for x in chunks(y, 1))


@lru_cache(maxsize=32768)
def thin(v):
    """Construct the unique relative thin representative of ω^v."""
    out = [1]
    for a in pieces(v):
        best = max(leaves(a), default=None)
        if best is None:
            out.append(2)
            b = a
        else:
            out.extend(strong(best)[1:])
            xs = pieces(a)
            b = normal(xs[1:]) if xs[0] == Atom(best) else a
        out.extend(x + 1 for x in thin(b)[1:])
    return tuple(out)


def expand(v):
    assert valid_cnf(v)
    return tuple(chain.from_iterable(crown(thin(a)) for a in pieces(v)))
