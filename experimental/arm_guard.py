"""外层各槽的有限返回比较，见 arm_guard.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from low.native_bt import _prefix, _word
from low.static_norm import rise

from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import translate
from .deep_alias import native, synthetic


def _remaining(c, b, w):
    cur = ()
    for k, (_, H) in enumerate(c):
        cur = rise(cur, tuple(op.atoms(H, b)))
        if cur > w:
            return c[k:]
    return ()


def _lower(F, p):
    root, H = F[-1][-1]
    slot = (root, _lower(H, p)) if H else (p, ())
    return F[:-1] + (F[-1][:-1] + (slot,),)


def _arms(H, x, p, A):
    yield H, None
    for i, (_, _, q) in enumerate(_word(H), 1):
        if q >= x:
            continue
        head = _prefix(H, i)
        for r in range(q + 1):
            new = _lower(head, r)
            if new == H:
                continue
            try:
                tests = qp.constraints(op.item(new, x), p)
            except ValueError:
                continue
            if all(b == u or qp.raw(A[u][b]) > W for b, u, W in tests):
                yield new, (i, r)


@lru_cache(maxsize=25000)
def _local(T, start):
    A = synthetic(T, start)
    return native(d.normalize_table(A, allow_gap=qp.allow_gap), start)


@dataclass(frozen=True)
class Failure:
    owner: int
    slot: int
    lower: tuple | None
    cut: int
    root: int


def _tests(T):
    G = op.encode(T)
    A = d.rows(G)
    if d.parents(A) != G or not qp.eligible(A):
        raise ValueError("需要有序查询表")
    for x, col in enumerate(T):
        prior = ()
        for i, (p, H) in enumerate(col):
            if H:
                for Y, lower in _arms(H, x, p, A):
                    F = col[:i] + ((p, Y),)
                    C = Y[0]
                    if C[0] != (x, ()):
                        raise ValueError("未用裸宿主开头")
                    vmax = rise(prior, tuple(op.atoms(Y, x)))
                    W = ()
                    for k, (u, h) in enumerate(C, 1):
                        W = rise(W, tuple(op.atoms(h, x + 1)))
                        previous = p if k == 1 else u
                        lo = C[k][0] + 1 if k < len(C) else 0
                        for b in range(lo, min(previous, p) + 1):
                            if b < previous and qp.raw(A[previous][b]) <= W:
                                continue
                            if any(
                                not rel and q >= b for e in W for _, _, rel, q in e
                            ) and not (
                                W[0] == qp.atoms(d.K(b)) and all(not e for e in W[1:])
                            ):
                                continue
                            if not all(
                                qp.raw(A[z][b]) > W
                                for z in range(b + 1, x)
                                if not any(A[z][b + 1 :])
                            ):
                                continue
                            if F[0][0] == b and vmax <= W:
                                continue
                            R = _remaining(T[b], b, W)
                            P = translate((R,) + T[b + 1 : x] + (F,), b, x + 1 - b)
                            B = C[:k] + P[0]
                            yield Failure(x, i, lower, k, b), Y, (B,) + P[1:]
            prior = rise(prior, tuple(op.atoms(H, x)))


def failure(T):
    """全部通过则返回 None，否则返回第一个失败的所有者、槽位、截断、查询和根。"""
    for item, Y, P in _tests(T):
        if Y < P:
            continue
        if Y > _local(P, item.owner + 1):
            return item
    return None
