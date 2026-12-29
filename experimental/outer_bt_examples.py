"""直接用实槽的累计和与归根投影核对两类 BT 支撑边界。"""

from collections import Counter
from itertools import pairwise

from full import double_code as dc
from full import template_promote as up
from full import template_self as s
from full.embedding import LIMIT, bt_standard


def bare(*p):
    return tuple((i, ()) for i in p)


I = ((),)
A = bare(0, 0)


def shift(f, n, bound=0):
    return tuple(
        tuple((p + n if p >= bound else p, shift(h, n, bound)) for p, h in c) for c in f
    )


def weak(u, v):
    return (bare(u),) + shift(v[1:], u + 1)


def key(f, z):
    return tuple(
        tuple(((p >= z, p - z if p >= z else p), key(h, z)) for p, h in c) for c in f
    )


def clip(f, z):
    live = True

    def read(t):
        nonlocal live
        out = []
        for c in t:
            if not live:
                break
            row = []
            for p, h in c:
                if p < z:
                    live = False
                    row.append((0, ()))
                    break
                row.append((p - z, read(h)))
                if not live:
                    break
            out.append(tuple(row))
        return tuple(out)

    return I + read(f)


def shape(t, z):
    k = 0
    while k < len(t) and t[k] == bare(z, z):
        k += 1
    suffix = t[k:]
    if not suffix:
        return
    assert suffix[0][0] == (z, ())
    old = suffix[0][1][0] if len(suffix[0]) > 1 else -1
    assert old < z

    def verify(f, d):
        for c in f:
            for i, (p, h) in enumerate(c):
                if p <= z + k:
                    assert p <= old or (d == 0 and i == 0 and p == z and not h)
                verify(h, d + 1)

    verify(suffix, 0)


def audit_table(t, postpone=False):
    """真实累计直接逐个比较，不用顶键或双游标。"""
    assert I <= t < LIMIT and not t[0] and all(t[1:])
    materials = []

    def walk(f, stack, depth):
        ancestors = []
        last = {}
        host = len(stack) - 1
        for i, c in enumerate(f):
            z = len(stack)
            if z == 0:
                stack += ((c, (), f[1:]),)
                ancestors.append(0)
                continue
            assert c and all(0 <= p < z for p, h in c)
            assert all(a >= b for a, b in pairwise(c))
            u = c[0][0]
            assert u == host or u in ancestors
            ancestors = [] if u == host else ancestors[: ancestors.index(u) + 1]
            ancestors.append(z)
            j = i + 1
            while j < len(f) and f[j][0][0] >= z:
                j += 1
            body = f[i + 1 : j]
            tree = key(f[i:j], z)
            assert u not in last or last[u] >= tree
            last[u] = tree
            Q = ()
            sums = []
            for i0, (x, h) in enumerate(c):
                a = key(h, z)
                while Q and Q[-1] < a:
                    Q = Q[:-1]
                Q += (a,)
                sums.append(Q)
                target = c[i0 + 1][0] if i0 + 1 < len(c) else -1
                if x == target:
                    continue
                while True:
                    entries, costs, right = stack[x]
                    k = next((j for j, P in enumerate(costs) if P > Q), len(costs))
                    y = entries[k][0] if k < len(costs) else -1
                    assert y >= target
                    if y == target:
                        break
                    x = y
                remainder = key((c[i0 + 1 :],), z)
                refill = key((entries[k:],), x)
                assert remainder <= refill
                if remainder == refill:
                    if x == 0:
                        assert target == -1
                        materials.append((depth, z, c, clip(f[i + 1 :], z)))
                        if postpone:
                            continue
                    assert key(body, z) < key(right, x)
            stack += ((c, tuple(sums), body),)
            for _, h in c:
                if h:
                    shape(h, z)
                    walk(h, stack, depth + 1)

    walk(t, (), 0)
    return materials


def check_block(d, p, r, sigma, expected):
    materials = audit_table(I + d, True)
    assert materials[0][3] == p and max(q for _, _, _, q in materials) == r
    assert bt_standard(r)
    assert dc.least(True, d) == sigma
    t = sigma + shift(d, len(sigma) - 1, 1)
    audit_table(t)
    assert bt_standard(t)
    assert up.admits(d) and up.install(up.promote(d)) == d
    assert dc.encode(True, t) == expected
    assert dc.decode(True, expected) == t
    assert dc.support(True, d) == tuple(x for x in dc.encode(True, sigma) if x > d)
    if dc.tree(True, d).head == d:
        assert s.unpack(True, s.lift(True, d)) == d
    return materials


def stairs(n, w):
    assert n >= 1 and w in (2, 3)
    return I + (bare(*([0] * w)),) + tuple(bare(x, x) for x in range(1, n))


def compare_stairs(n, w, extra):
    H = stairs(n, w)
    V = stairs(n + extra, w)
    P = H + weak(n, V)
    d = (A,) + shift(P[1:], 1)
    assert bt_standard(P) == (not extra)
    r = V if extra else P
    sigma = r if w == 3 else I
    w0 = (d,) if w == 2 else dc.encode(True, sigma) + (d,)
    M = check_block(d, P, r, sigma, w0)
    assert any(c == bare(n + 1) and q == V for _, _, c, q in M)
    assert bool(dc.support(True, d)) == (w == 3 and bool(extra))
    assert dc.admissible(True, (d,)) == (w == 2 or not extra)


def J(k, u):
    if k == 1:
        return (bare(u, 0),)
    return (((u, ()), (0, J(k - 1, u + 1))),)


def H_of(k):
    assert k >= 1
    return I + (((0, J(k, 1)),),)


def K(k, u, v):
    if k == 1:
        return (bare(u, 0),) + (weak(u + 1, v) if v else ())
    return (((u, ()), (1, K(k - 1, u + 1, v))),)


def covered(k, v=()):
    return (A, ((1, K(k, 2, v)),))


def nested(k, delta):
    P = H_of(k)
    V = H_of(k + delta) if delta is not None else ()
    d = covered(k, V)
    assert bt_standard(P)
    assert dc.lift(True, P) == covered(k)
    if not V:
        assert dc.least(True, d) == P
        assert dc.encode(True, P) == (d,)
        assert dc.decode(True, (d,)) == P
        assert dc.encode(True, P + shift(d, 1, 1)) == (d, d)
        return
    r = max(P, V)
    prefix = (covered(k + 1),) if delta > 0 else ()
    M = check_block(d, P, r, r, prefix + (d,))
    assert any(dep == k and c == bare(k + 2) and q == V for dep, _, c, q in M)
    assert dc.support(True, d) == prefix
    assert dc.admissible(True, (d,)) == (delta <= 0)
    assert dc.lift(True, P) < d < dc.lift(True, H_of(k + 1))


def run():
    counts = Counter()
    for n in (1, 2, 5, 15, 29):
        for w in (2, 3):
            for extra in (0, 1):
                compare_stairs(n, w, extra)
                counts["root probes"] += 1
    for k in (1, 2, 4, 8, 14):
        for delta in (None, -1, 0, 1):
            if delta is not None and k + delta < 1:
                continue
            nested(k, delta)
            counts["enclosing prices"] += 1
    return counts


if __name__ == "__main__":
    print(run())
