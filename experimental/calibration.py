"""强锚与混合副列的冲突，以及 A,25 到 (0)(1^(2,2)) 的分支比较。"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, parse_bt
from . import query_price as qp
from .strong_anchors import Q, K, I, endpoint

A = (1, 3, 8, 9, 2, 5, 13, 21)
Y = A + (25,)
X = parse_bt("(0)(1^(2,2))")
W = A + (23, 4, 9, 22, 35, 38)
OLD = parse_bt("(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(3)(1)")


def move(g, d):
    return tuple(tuple((p + d, move(h, d)) for p, h in c) for c in g)


def nest(t):
    """外名 0 固定，内部宿主号加一，再接入新高度的第一列。"""
    def inner(g):
        return tuple(tuple((p + int(p > 0), inner(h)) for p, h in c) for c in g)

    c = ((1, ()),) + inner(t)[1]
    return ((), ((0, (c,)),))


def iterate(b, n):
    for _ in range(n):
        b = nest(b)
    return b


def index(n):
    """X 的第 n 支。"""
    return iterate(parse_bt("(0)(1)"), n)


def tilted(m):
    """Y 的第 m 支的混合读价。"""
    return iterate(parse_bt("(0)(1^(2,1),1^(2)(2))"), m)


def triple(k):
    return (24 + 19 * k, 32 + 19 * k, 40 + 19 * k)


def term(m):
    return A + sum((triple(k) for k in range(m)), ())


def inverse_index(n):
    if n < 2:
        raise ValueError("公式从第 2 支开始")
    return term(n - 2) + (23 + 19 * (n - 2), 5, 8, 10)


def raw_index(n):
    """外名编译器的非标准 Y 形状，供原生标准化交叉检验。"""
    if n < 2:
        raise ValueError("公式从第 2 支开始")
    v = (1, 2, 4, 9, 14, 16, 13, 22, 44, 66)
    for j in range(n - 2):
        v += (75 + 53 * j, 97 + 53 * j, 119 + 53 * j)
    return v + (73 + 53 * (n - 2), 9, 14, 16)


def raw_tilt(m):
    v = (1, 2, 4, 9, 22, 35)
    for j in range(m):
        v += (40 + 31 * j, 53 + 31 * j, 66 + 31 * j)
    return v


def check_rows(w, n, extra):
    def row(i, pp, high=None):
        v = a[i]
        if high is not None:
            assert v[-1] == (wy.extend((), 4, 1), high)
            v = v[:-1]
        assert all(wy.degree(h) == 0 for h, p in v)
        assert tuple(p for h, p in v) == pp

    a = wy.rows(w)
    row(4, (0,))
    for j in range(n + 1):
        q = 5 + 3 * j
        row(q, (4 if not j else q - 1, 4), 4)
        row(q + 1, (q, q, q), q)
        row(q + 2, (q + 1, q, q), q)
    if extra:
        x = 8 + 3 * n
        row(x, (x - 1, 4))
        row(x + 1, (4, 4), 4)
        row(x + 2, (x + 1, 4), 4)
        row(x + 3, (x + 2, 4))


def atoms(g):
    def emit(t, d):
        for c in t:
            if not c:
                yield d, True, -1
            for j, (p, h) in enumerate(c):
                yield d, not j, p
                yield from emit(h, d + 1)
    return tuple(emit(g, 0))


def shortcut(m):
    """由 X[m+2] 取安全前缀和六个正步得到 tilted(m)。"""
    def lift(h):
        return iterate(((), ((0, h),)), m)

    b = bt_step(X, m + 2)
    k = K(1, 0)
    raw = lift((((1, ()), (0, I(2))),))
    assert atoms(b)[:len(atoms(raw))] == atoms(raw)
    b = bt_step(raw, 2)
    first = lift(k + I(2))
    assert atoms(bt_step(b, 1))[:len(atoms(first))] == atoms(first)
    b = bt_step(first, 1)
    first = lift(k + I(1))
    assert atoms(b)[:len(atoms(first))] == atoms(first)
    b = bt_step(first, 2 if m else 1)
    assert b == iterate(((), ((0, k), (0, k))), m)
    b = bt_step(b, 1)
    first = iterate(((), ((0, k), (0, I(1) + I(2)))), m)
    assert atoms(b)[:len(atoms(first))] == atoms(first)
    assert bt_step(first, 1) == tilted(m)


def check_family(m):
    b = tilted(m)
    up, lo = index(m + 2), index(m + 1)
    assert up == bt_step(X, m + 2) and lo == bt_step(X, m + 1)
    assert lo < b < up and bt_standard(b) and bt_standard(up)
    shortcut(m)
    y = term(m)
    assert y == wy.step(Y, m) and wy.standard(y)
    x = inverse_index(m + 2)
    assert y < x < wy.step(Y, m + 1) and wy.standard(x)
    check_rows(y, m, False)
    check_rows(x, m, True)
    for t in (b, up):
        g = OLD + move(t[1:], 4)
        assert qp.normalize(g, verify=True) == t
    assert normalize(raw_index(m + 2)) == x and normalize(raw_tilt(m)) == y


def competing():
    """输出两个候选在同一 BT 表上给出的不同原像。需要含混合共享副列的版本。"""
    from . import mixed_shared as mixed, reverse_open as inv

    out = []
    for n, b in [(0, Q)] + [(v, endpoint(v)) for v in range(10, 18)]:
        w = normalize(inv.compile_bt(b))
        assert wy.standard(w) and mixed.predict(w) == b
        assert W + (34,) < w < W + (34, 61)
        out.append((n, w))
    assert out[0][1] == W + (34, 60)
    assert out[1][1] == W + (34, 60, 102)
    return out


def main(n=10, mixed=False):
    for j in range(n + 1):
        check_family(j)
    print("已核对两个方向的分支公式，各", n + 1, "个点。")
    if mixed:
        for j, w in competing():
            print("Q" if not j else f"T{j}", "对应 W 后接", *w[len(W):])


if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10, "--mixed" in sys.argv[2:])
