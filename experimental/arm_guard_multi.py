"""在任意深度的任一列上作外根检验。见 arm_guard_multi.md。"""

from __future__ import annotations

from dataclasses import dataclass

from low.static_norm import rise

from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import translate
from .arm_guard import _arms, _local, _remaining
from .deep_alias import synthetic


def _prior(stack, j, W):
    w = ()
    for p, key in stack[j]:
        if key is None:
            return p
        w = rise(w, key)
        if w > W:
            return p
    return -1


def _exits(H, x, p):
    """沿封顶路径找到首次越出高度的旧父号。"""

    def visit(T, start, ancestors, path):
        stack = ancestors.copy()
        for j, c in enumerate(T):
            t = start + j
            slots = []
            W = ()
            for k, (q, h) in enumerate(c, 1):
                if h:
                    stack[t] = slots + [(q, None)]
                    yield from visit(h, t + 1, stack, path + ((j, k - 1),))
                key = tuple(op.atoms(h, t))
                slots.append((q, key))
                W = rise(W, key)
                if k < len(c) and c[k][0] >= x:
                    continue
                u = q
                while u > x:
                    u = _prior(stack, u, W)
                if u == x:
                    if W != d.ONE:
                        raise ValueError("非单空宿主出口")
                    u = p
                lo = c[k][0] + 1 if k < len(c) else 0
                if 0 <= lo <= u:
                    yield path, j, k, t, u, lo, W, T[j:]
            stack[t] = slots

    return visit(H, x + 1, {}, ())


@dataclass(frozen=True)
class Test:
    owner: int
    slot: int
    lower: tuple | None
    route: tuple
    column: int
    cut: int
    stop: int
    root: int


def tests(T, *, start=0, lower=True):
    """T 的列号从 start 起计。start>0 时补上强辅助前缀。"""
    A = synthetic(T, start)
    for x, col in enumerate(T, start):
        prior = ()
        for i, (p, H) in enumerate(col):
            if H and p >= start:
                arms = _arms(H, x, p, A) if lower else [(H, None)]
                for Y, special in arms:
                    F = col[:i] + ((p, Y),)
                    vmax = rise(prior, tuple(op.atoms(Y, x)))
                    for path, j, k, t, u, lo, W, Z in _exits(Y, x, p):
                        for b in range(max(start, lo), min(u, p) + 1):
                            if b < u and qp.raw(A[u][b]) <= W:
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
                            R = _remaining(T[b - start], b, W)
                            P = translate(
                                (R,) + T[b + 1 - start : x - start] + (F,), b, t - b
                            )
                            B = Z[0][:k] + P[0]
                            yield Test(x, i, special, path, j, k, t, b), Z, (B,) + P[1:]
            prior = rise(prior, tuple(op.atoms(H, x)))


def failure(T, *, start=0):
    for item, Y, P in tests(T, start=start):
        if Y < P:
            continue
        if Y > _local(P, item.stop):
            return item
    return None
