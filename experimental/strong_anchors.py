"""1,3,8 之后的八个候选点和两个区分点，见 strong_anchors.md。

只核对各系统的真实分支、给定读法的有限嵌入及标准性，不假定跨系统等秩。
"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt, show_bt

from . import dynamic_norm as dy
from . import open_price as op
from . import query_price as qp

P = (1, 3, 8)
Q = parse_bt("(0)(1^(2,1),1^(2,1),1)(2^(3,1),2^(3,1),2)")
TAIL = {
    10: "(3^(4,1),1)",
    11: "(3^(4,1),2)",
    12: "(3^(4,1),2^(4),1)",
    13: "(3^(4,1),2^(4)(4))",
    14: "(3^(4,1),3)",
    15: "(3^(4,1),3^(4),1)",
    16: "(3^(4,1),3^(4)(4))",
    17: "(3^(4,1),3^(4,1),3)",
}
PROBE = {13: P + (12, 21, 28), 16: P + (15, 27, 42)}


def I(x):
    return (((x, ()),),)


def K(x, p):
    return (((x, ()), (p, ())),)


def endpoint(v, probe=False):
    if not probe:
        return Q + parse_bt(TAIL[v])
    if v not in PROBE:
        raise ValueError("区分点只标为 13 和 16")
    return Q + (((2, K(3, 0)), (1 if v == 13 else 2, I(3)), (1, ())),)


def follow(t, path):
    for c in path:
        t = bt_step(t, int(c))
    return t


def F(x, p, s):
    return ((p, K(x, s)), (p, K(x, s)), (p, ()))


def pairs(v, m, *, amount=None, close=True):
    """m 对，最后一对可缩为一列。amount=None 时每对多加一枚 I。"""
    g = list(Q)
    for j in range(1, m + 1):
        a, b = 2 * j - 1, 2 * j
        x = b + 1
        p = a if v == 13 else b
        c = ((b, K(x, 0)),) + ((p, I(x)),) * (j if amount is None else amount)
        if close and j == m:
            g.append(c + ((0, I(x)),))
        else:
            g.append(c + ((0, K(x, 0)), (0, ())))
            g.append(F(x + 1, x, 0))
    return tuple(g)


def check_source(v, m, *, uniform=False):
    """从原生 Y 分支逐列读回低父、高父和共同高源。"""
    w = wy.step(PROBE[v], m - 1) if uniform else wy.step(P + (v,), m)
    assert wy.standard(w)
    rows = wy.rows(w)
    assert len(w) == 3 + 2 * m
    for j in range(1, m + 1):
        a, b = 2 * j - 1, 2 * j
        p = a if v == 13 else b
        r = 1 if uniform else j
        left, right = rows[b + 1 : b + 3]
        assert left[-1] == (wy.extend((), 0, 1), 0)
        assert right[-1] == (wy.extend((), 0, 1), b + 1)
        assert tuple(t for h, t in left[:-1]) == (b,) + (p,) * r
        assert tuple(t for h, t in right[:-1]) == (b + 1,) * (r + 2)
        roots = (0,) + ((1,) if uniform else tuple(range(1, b, 2)))
        assert tuple(wy.root(h) for h, t in left[:-1]) == roots
        assert tuple(wy.root(h) for h, t in right[:-1]) == roots + (b + 1,)


def embedded(a, b, f):
    aa, bb = (dy.rows(op.encode(t)) for t in (a, b))
    assert qp.eligible(aa) and qp.eligible(bb)
    assert len(f) == len(a) and f[0] == 0 and all(r < s for r, s in zip(f, f[1:]))
    # 唯一实际外名是 0，平移只影响相对宿主，编码后的查询词不变。
    assert all(aa[j][i] <= bb[f[j]][f[i]] for j in range(len(a)) for i in range(j))


def check_pairs(v, n):
    check_source(v, n)
    check_source(v, n + 1, uniform=True)
    t = endpoint(v)
    u = pairs(v, n)
    low = bt_step(t, n)
    embedded(low, u, (0, 2 * n - 1, 2 * n, 2 * n + 1))
    more = bt_step(t, n + 1)
    cut = follow(more, "1" if v == 13 else "11101000")
    assert cut == low[:-1] + (low[-1] + ((1, ()),),)
    high = bt_step(cut, n)
    assert high == pairs(v, n, amount=n, close=False)
    embedded(u, high, tuple(range(len(u))))
    norm = qp.normalize(u, verify=True)
    assert norm == low[:-1] + (low[-1] + ((0, I(3)),),)
    assert low < norm < more and bt_standard(norm)
    probe = endpoint(v, True)
    probe_branch = pairs(v, n + 1, amount=1)
    assert bt_step(probe, n) < probe_branch < bt_step(probe, n + 1)
    assert bt_standard(probe_branch)


def clipped_branch(v, n):
    """对 10、11、12、14、15、17 的候选原生分支逐块读回。"""
    z = wy.step(P + (v,), n)
    assert wy.standard(z)
    rows = wy.rows(z)
    g = list(Q)

    def row(i, lo, s=None, a=None):
        r = rows[i]
        if s is not None:
            assert r[-1] == (wy.extend((), s, 1), a)
            r = r[:-1]
        assert all(wy.degree(h) == 0 for h, _ in r)
        assert tuple(p for h, p in r) == lo

    if v in (10, 12, 15):
        assert len(z) == 3 + 3 * n
        for j in range(n):
            p = j * 3
            h = (1 if v == 10 else 2) * (j + 1)
            lo = (p + 2,) * (h - 1) + (p + (1 if v == 12 else 2),)
            row(p + 3, lo)
            row(p + 4, (p + 3,) * (h + 1), p + 3, p + 3)
            row(p + 5, (p + 4,) * (h + 2), p + 3, p + 4)
            c = ((p + 2, K(p + 3, p)),)
            if v != 10:
                c += ((lo[-1], I(p + 3)),)
            g.append(c)
            if j + 1 == n:
                g.append(((p + 3, K(p + 4, p + 3)), (p + 3, I(p + 4))))
            else:
                g.extend((F(p + 4, p + 3, p + 3), F(p + 5, p + 4, p + 3)))
    elif v == 11:
        assert len(z) == 3 + 2 * n
        for j in range(n):
            q = 3 + 2 * j
            row(q, (q - 1,), 0, 0)
            row(q + 1, (q,) * 2, 0, q)
            upper = ((0, I(q)),) if j + 1 == n else ((0, K(q, 0)), (0, ()))
            g.append(((q - 1, K(q, 0)),) + upper)
            if j + 1 < n:
                g.append(F(q + 1, q, 0))
    else:
        assert v in (14, 17) and len(z) == 3 + n
        for j in range(n):
            x = j + 3
            p = 1 if v == 14 else x - 1
            row(x, (x - 1, p), 0, 1)
            if j + 1 == n:
                upper = ((p, I(x) * 2),)
            else:
                upper = ((p, K(x, 0)), (1, ()))
            g.append(((x - 1, K(x, 0)),) + upper)
    return tuple(g)


def full_endpoint(v, probe=False):
    if probe:
        return Q + parse_bt("(3^(4,1),3^(4)(4),2)")
    if v == 15:
        return Q + parse_bt("(3^(4,1),3^(4)(4),1)")
    if v == 16:
        return Q + parse_bt("(3^(4,1),3^(4)(5))")
    return endpoint(v)


def full_pairs(m, *, amount=None, close=True):
    g = list(Q)
    for j in range(1, m + 1):
        x = 2 * j + 1
        h = I(x) * (j + 1 if amount is None else amount)
        c = ((x - 1, K(x, 0)), (x - 1, h))
        if close and j == m:
            g.append(c + ((0, I(x)),))
        else:
            g.append(c + ((0, K(x, 0)), (0, ())))
            g.append(F(x + 1, x, 0))
    return tuple(g)


def check_full(n):
    t = full_endpoint(16)
    u = full_pairs(n)
    low = bt_step(t, n)
    embedded(low, u, (0, 2 * n - 1, 2 * n, 2 * n + 1))
    more = bt_step(t, n + 1)
    cut = follow(more, "2" + "1" * (n + 1) + "1101000")
    assert cut == low[:-1] + (low[-1] + ((1, ()),),)
    high = bt_step(cut, n)
    assert high == full_pairs(n, amount=n + 1, close=False)
    embedded(u, high, tuple(range(len(u))))
    norm = qp.normalize(u, verify=True)
    assert norm == low[:-1] + (low[-1] + ((0, I(3)),),)
    assert low < norm < more and bt_standard(norm)
    probe = full_endpoint(16, True)
    v = full_pairs(n + 1, amount=2)
    assert bt_step(probe, n) < v < bt_step(probe, n + 1) and bt_standard(v)
    a = full_endpoint(15)
    c = clipped_branch(15, n)
    c = tuple(
        z[:-1] + ((z[-1][0], I(i) * 2),) if 2 < i and i % 3 == 0 else z
        for i, z in enumerate(c)
    )
    assert bt_step(a, n - 1) < c < bt_step(a, n) and bt_standard(c)
    a = endpoint(17)
    c = clipped_branch(17, n)
    chain = tuple(((3 + n - 1 + i, ()),) for i in range(n + 1))
    c = c[:-1] + (c[-1][:-1] + ((c[-1][-1][0], chain),),)
    assert bt_step(a, n - 1) < c < bt_step(a, n) and bt_standard(c)


def check(nmax=12):
    for v in range(10, 18):
        t = endpoint(v)
        assert bt_standard(t)
        if v in PROBE:
            assert bt_standard(endpoint(v, True)) and endpoint(v, True) < t
            assert PROBE[v] < P + (v,) and wy.standard(PROBE[v])
        for n in range(1, nmax + 1):
            if v in PROBE:
                check_pairs(v, n)
            else:
                u = clipped_branch(v, n)
                assert bt_step(t, n - 1) < u < bt_step(t, n)
                assert bt_standard(u)
        print(P + (v,), show_bt(t))
        if v in PROBE:
            print("  区分点", PROBE[v], show_bt(endpoint(v, True)))
    for n in range(1, nmax + 1):
        check_full(n)
    print(
        "完整接触的第二种赋值", show_bt(full_endpoint(15)), show_bt(full_endpoint(16))
    )
    print("已核对八个候选点与两个区分点，各", nmax, "个正支")


if __name__ == "__main__":
    import sys

    check(*(int(v) for v in sys.argv[1:]))
