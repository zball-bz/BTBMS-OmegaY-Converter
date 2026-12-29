"""原实表上的保护首列、真实正文与完整移位正文。

输入是 Y 相对头。普通弱段只取无新增 ε 叶的批次。真双裸头内部以
graded_letters 的较小头翻译作参数，本层不调用升降帽办理后再作比较。
"""

from collections import Counter
from full import template_self as ts, weak_y as w
from . import (
    graded_gate as gg,
    graded_letters as g,
    graded_letters_caps as cap,
    pulse_caps as pc,
)
from .graded_origin import Trace
from .graded_frontier import width, divide
from .graded_seam import matching


def entries(t):
    """从第一实付低端列定位 q、物理低端 F、真正返回点 z 及价格 s。"""
    a, A, T = t.a, t.A, t.T
    for F in T:
        q = a.R[F][0][1]
        if q < 2 or q > 2 and q not in T or A[F][q] < g.P:
            continue
        W = width(divide(T[F], q)[0])
        if any(
            a.R[j][0][1] == q
            and j in T
            and not g.fee_less(W, width(divide(T[j], q)[0]))
            for j in range(q + 1, F)
        ):
            continue
        for l, P, top, W, b, U, B, z in matching(t, q, F):
            if z is None or U != B:
                continue
            yield q, F, z, W, top


def supplied(t, q, z):
    """复制至低端首项、决定私价的各点，必要时再加一枚真实孩子固定主位饱和。"""
    A = t.A
    stop = z + 1 + int(z + 1 < len(A) and A[z + 1][z] >= g.B)
    rows = list(A[: z + 1])
    y = t.a.y[: z + 1]
    pr = w._unpack(y + (1,), False)[1]
    for r in range(q + 1, stop):
        p = w._copy(pr, rows, A[r], q, z - q)
        n = w._save(pr, p, True)
        y += (n,)
        rows.append(p)
        pr.append(w._profile(pr, p, n))
    return y[2:]


def block(packet, q):
    d, packet = g.split(packet)
    out = [g.bare(q, q)] * d
    front = g.get(False, False)
    inner = g.Packet(
        tuple(front.tree(r, 0) for r in packet.kids),
        ts.map_cnf(packet.v, False, front.move_small),
    )
    g.put_bkids(out, q + 1, q, tuple(range(2, q + 1)), inner)
    return tuple(out)


def price(W, q):
    return tuple(pc.price(block(h, q), q) for h in W)


def interval(t, i, end):
    a = t.a
    # 整行费率测试使用了所有实号，这里在每一低片重新取自己的实际名表。
    cache = a.a.fees
    a.a.fees = {}
    try:
        p = g.ypacket(a.y, a.a, i + 1, end, a.y[i], tuple(range(2, i + 1)))
        return block(p, i)
    finally:
        a.a.fees = cache


def earliest(v, q, z):
    """z 及以后缩回 q，第一次出现间隙旧号时只放 q 一裸。"""
    out = []
    for c in v:
        r = []
        for p, h in c:
            if q <= p < z:
                assert p == q
                r.append((q, ()))
                return tuple(out) + (tuple(r),), True
            np = p - (z - q if p >= z else 0)
            h1, cut = earliest(h, q, z)
            r.append((np, h1))
            if cut:
                return tuple(out) + (tuple(r),), True
        out.append(tuple(r))
    return tuple(out), False


def experiment(h, copy=True):
    t = Trace(h)
    c = Counter()
    for q, F, z, W, top in entries(t):
        A = interval(t, q, F)
        y = t.a.y
        end = g._stop(y, z + 1, y[z])
        body = interval(t, z, end)
        s = price(W, q)
        V = body[: pc._high(body, 0, z, s, z + 1)]
        beta = cap.cutthrough(A, q, s)
        B = cap.cutthrough(V, z, s)
        expected = g._copy(beta, q, z - q)
        oldcut, hit = earliest(V, q, z)
        projected = cap.cutthrough(oldcut, q, s)
        assert B <= expected and projected <= beta, ("guard", q, z)
        if V:
            c["V"] += 1
        if A:
            c["A"] += 1
        if V and A:
            c["both"] += 1
        if F < z:
            c["weak"] += 1
        if top is not None:
            c["bounded"] += 1
        if V != B:
            c["change"] += 1
        if hit:
            c["old"] += 1
        if beta != A:
            c["shadow"] += 1
        if A and B == expected:
            c["exact"] += 1
        c["cases"] += 1
        if copy and F > q + 1:
            ystar = supplied(t, q, z)
            vstar = Trace(ystar)
            U = interval(vstar, z, F + z - q)
            assert cap.cutthrough(U, z, s) == expected, ("copy", q, F, z)
            if U != g._copy(A, q, z - q):
                c["copy_changes"] += 1
            if not ts.py.internal((1, 2) + ystar):
                c["other_return"] += 1
            c["copies"] += 1
    return c


def tests(first=10, n=1000, seed=517):
    c = Counter()
    for h in gg.samples(first, n, seed):
        if ts.leaves(False, h):
            continue
        try:
            c += experiment(h)
        except Exception:
            print("failure", h, flush=True)
            raise
        c["samples"] += 1
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
