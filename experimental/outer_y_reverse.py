"""Y 的首锚回投与漏掉的外根比较。参看 OUTER_Y_ANCHOR.md。
只运行针对证明边界的几个参数族。
"""

from collections import Counter

from full import double_code as dc
from full import strong as st
from full import weak_y as w

L = w.extend((), 0, 0)
B = w.extend((), 1, 0)
R = (1, 2)


def direct(d):
    """直接写 T_p 的全段，包含后续的 4 块和可能的终末修正。"""
    assert d and d[0] == 4 and min(d[1:], default=5) > 4
    A = w.encode(R + d, check=False)
    out = list(A[:2])
    for j, c in enumerate(A[3:], 3):
        if d[j - 2] == 5:
            return w.decode(tuple(out))[2:] + (4,)
        bad = max((i for i in range(2, j) if c[i] == B), default=None)
        if bad is None and c[1] == B and c[2] == L:
            bad = 2
        if bad is not None:
            parent = max(i for i in range(2, j) if c[i])
            u = w.decode(tuple(out))
            c0 = out[bad - 1]
            father0 = max(i for i, h in enumerate(c0) if h)
            mass = u[bad - 1] - u[father0]
            return u[2:] + (u[parent - 1] + 1 + mass,)
        out.append((L,) + tuple(w.moved(h, 2, -1) for h in c[2:]))
    return w.decode(tuple(out))[2:]


def original(d):
    A, P = w.packed(R + d, False)
    return st._demand(A, P, 2)


def pieces(d):
    """逐个完整弱区取相对薄词。"""
    i = 1
    while i < len(d):
        owner = next(v for v in reversed(d[:i]) if v < d[i])
        if d[i] != owner + 1:
            i += 1
            continue
        j = i + 1
        while j < len(d) and d[j] > owner:
            j += 1
        yield (1,) + tuple(x - owner + 1 for x in d[i:j])
        i = j


def peak(z):
    return z[: next((i for i in range(2, len(z)) if z[i] < 4), len(z))]


def floor(s, d):
    start = 2
    for block in st.pieces(s):
        if block < d:
            return s[:start]
        start += len(block)
    return s


def material(d):
    S = R + direct(d)
    J = max((S,) + tuple(map(peak, pieces(d))))
    assert st.standard(J)
    return S, J, floor(J, d)


def returns(t, base):
    """扫描每一对原生返回，返回全部失败的 (源, 落点, 首次失败位)。"""
    A, P = w.packed(t, False)
    failures = []
    for i in range(base, len(t) - 1):
        for z in range(i + 1, len(t) - 1):
            if A[z][:i] != A[i]:
                continue
            for j in range(z + 1, len(t)):
                b = w._copy(P, A, A[j - z + i], i, z - i)
                if A[j] != b:
                    if A[j][::-1] > b[::-1]:
                        failures.append((i, z, j))
                    break
    return sorted(failures, key=lambda x: (x[2], x[0], x[1]))


def common(d, S, expect):
    assert not returns(R + d, 2)
    assert R + original(d) == R + direct(d) == S
    _, J, F = material(d)
    assert J >= S and F == st.least(d) == expect
    assert st.standard(F + d)
    return J


def shortest(b):
    assert b >= 5
    d = (4, 8, 9, b + 7)
    S = (1, 2, 4, 5, b + 3)
    Z = R + (b,)
    assert common(d, S, Z) == Z
    assert tuple(pieces(d)) == (Z,)
    assert returns(S, 1)[0] == (1, 3, 4)
    assert not st.standard(S)
    assert not st.standard(R + (b - 1,) + d)


def seam(a, n, added):
    assert a >= 4 and n >= 1
    m = n + int(added)
    x = tuple(a + 2 * j for j in range(m))
    y = tuple(a + 4 * (j + 1) for j in range(n))
    Z = R + x
    S = R + x[:n] + tuple(v + x[n - 1] - 1 for v in Z[1:])
    d = (4,) + y + tuple(v + y[-1] - 1 for v in Z[1:])
    E = R if a == 4 else Z if added else S
    assert common(d, S, E) == (Z if added else S)
    assert tuple(pieces(d)) == (Z,)
    failures = returns(S, 1)
    if added:
        assert S[: n + 2] == Z[: n + 2] and S[n + 2] + 1 == Z[n + 2]
        assert failures and failures[0] == (1, n + 2, len(S) - 1)
        assert not st.standard(S)
    else:
        assert not failures and st.standard(S)
    if a == 4:
        assert dc.decode(False, (d,)) == R + d
    elif added:
        cap = (4,) + y + (y[-1] + 2,)
        assert dc.lift(False, Z) == cap > d
        assert dc.support(False, d) == (cap,)
        assert not dc.admissible(False, (d,))
        assert dc.decode(False, (cap, d)) == Z + d
    else:
        assert dc.lift(False, S) == d
        assert dc.decode(False, (d,)) == S


def frontier(v):
    """同一列中补一个 B、两个 B、下方第二行及早号处的足额。"""
    d = (4, 9, 14, v)
    assert direct(d) == original(d)
    if v in [16, 17, 18]:
        assert direct(d) == (5, 8, 10)
    H = st.least(d)
    if H is not None:
        assert material(d)[-1] == H


def run():
    c = Counter()
    for b in (5, 6, 13, 96, 4031, 10**35):
        shortest(b)
        c["minimal family"] += 1
    for a, n in (
        (4, 1),
        (4, 7),
        (4, 19),
        (5, 1),
        (5, 7),
        (9, 23),
        (101, 5),
        (10**35, 4),
    ):
        for added in (False, True):
            seam(a, n, added)
            c["long seam"] += 1
    for v in (
        5,
        6,
        7,
        8,
        9,
        10,
        15,
        16,
        17,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28,
        10**40,
    ):
        frontier(v)
        c["boundary markers"] += 1
    return c


if __name__ == "__main__":
    print(run())
