"""正对角串上的多重末款。直接公式与通用程序独立核对，见 graded_bell.md。"""

from __future__ import annotations

from itertools import accumulate, combinations_with_replacement, pairwise
from math import comb

from full import double_code as dc
from full import strong
from full import template_self as ts
from full import weak_y as wy
from full.chain_mass import direct
from full.graft_y import thin_power
from low.native_bt import _copy, bt_step, show_bt

from . import graded_letters as g
from . import graded_static as ph
from .graded_scope import Scope


def indices(ns):
    if isinstance(ns, int):
        ns = (1,) * ns
    ns = tuple(ns)
    if (
        not ns
        or any(not isinstance(n, int) or n <= 0 for n in ns)
        or any(a < b for a, b in pairwise(ns))
    ):
        raise ValueError("需非增正次数表。")
    return ns


def bell(m):
    out = [1]
    for n in range(m):
        out.append(sum(comb(n, k) * out[k] for k in range(n + 1)))
    return tuple(out)


def weights(ns):
    """在每次迭代中只保留可用地址的次数和质量。"""
    ns = indices(ns)
    a = [(0, 2), (0, 1)]
    u = [2]
    for n in ns:
        a.extend((j, 1) for j in range(n + 1))
        value = sum(w for _, w in a)
        u.append(value)
        b = []
        for j, w in a:
            if j:
                b.extend((k, b[-1][1]) for k in range(j))
            b.append((j, value))
            value -= w
        a = b
    return tuple(u)


def compressed(ns):
    ns = indices(ns)
    if ns[0] == 1:
        return bell(len(ns) + 2)[2:]
    return tuple(accumulate(direct(ns)[1:], initial=2))


def y_data(ns, price=(1,)):
    ns = indices(ns)
    d = len(ns)
    if not price:
        raise ValueError("需要正价。")
    u = compressed(ns)
    q = tuple(m - n for n, m in pairwise(u))
    a = [4]
    for v in u[1:]:
        a.append(a[-1] + v)
    z = a[-1] + u[-1] + 1
    v = z + u[-1] + 2
    h = tuple(a) + (z, v, v + u[-1] - ns[-1])
    for i in range(d, 1, -1):
        r = a[i] + u[i] - ns[i - 1] + 1
        h += (a[i], r, r + u[i - 1] - ns[i - 2])
    h += (a[1],)
    m = a[1] + 5
    if price == "*":
        h += (m, m + 2)
    elif price != (1,):
        h += tuple(
            m - 1 + x for c in g.old._contract(tuple(price)) for x in thin_power(c)
        )
    s = (1, 2) + u[1:] + (u[-1] + q[-1] + 1,)
    crown = (1,) + q + (q[-1] + 1,)
    return crown, s, h


def y_word(ns, price=(1,)):
    p, s, h = y_data(ns, price)
    return p + s[1:] + h


def K(z, p, n=1):
    return (g.bare(z, z),) * (n - 1) + (g.bare(z, p),)


def D(z, p, ns):
    return tuple((p, (g.bare(z, z),) * n) for n in ns)


def quote(T, z, n):
    if T == "*":
        return (g.bare(z, 0),)
    return tuple(g.bare(z) if not c else _copy((c,), 0, z + n)[0] for c in T)


def terminal(z, level, parents, ns, price):
    n = ns[level]
    if len(parents) == 1:
        if level:
            return K(z, parents[0], n)
        return (g.bare(z, z),) * (n - 1) + quote(price, z, n)
    p = parents[-1]
    y = z + n
    right = terminal(y, level - 1, parents[:-1], ns, price)
    return (g.bare(z, z),) * (n - 1) + (
        g.bare(z) + D(y, p, ns[: level - 1]) + ((p, right),),
    )


def atom(ns, x, z, parents, price):
    d = len(ns)
    n = ns[-1]
    yield (
        D(z, x, ns[:-1])
        + ((x, K(z, x, n)),)
        + (D(z, x, (n - 1,)) if n > 1 else ())
        + g.bare(x)
    )
    yield g.bare(z, z)
    yield g.bare(z + 1, z + 1)
    h = terminal(z + 3, d - 1, parents, ns, price)
    yield g.bare(z + 2) + D(z + 3, x, ns[:-1]) + ((x, h),)


def compact(ns, price=((),)):
    ns = indices(ns)
    d = len(ns)
    b = [()]
    for k in range(1, d):
        b.append(D(k, k - 1, ns[:k]))
    b.extend(atom(ns, d - 1, d, (0,) + tuple(range(d - 1)), price))
    return tuple(b)


def v2(k):
    return (k & -k).bit_length() - 1


def block(ns, k, price=((),)):
    """单独计算第 k 个五列块。k 从 0 开始。"""
    ns = indices(ns)
    d = len(ns)
    if not 0 <= k < 1 << (d - 1):
        raise ValueError("五列块号越界。")
    t = 5 * k
    entry = D(t, t - 5 * (k & -k), ns[: d - 1 - v2(k)]) if k else ()
    h = v2(k + 1)
    earlier = tuple(t - 5 * ((1 << j) - 1) for j in range(h, 0, -1))
    root = earlier[0] if earlier else t
    return (entry,) + tuple(atom(ns, t, t + 1, (root,) + earlier, price))


def blocks(ns, price=((),)):
    ns = indices(ns)
    d = len(ns)
    for k in range(1 << (d - 1)):
        yield from block(ns, k, price)


def pair(ns, price_y=(1,), price_bt=((),)):
    return y_word(ns, price_y), tuple(blocks(ns, price_bt))


def check(ns, full=False, price_y=(1,), price_bt=((),)):
    ns = indices(ns)
    k = len(ns)
    y, b = pair(ns, price_y, price_bt)
    _p, s, h = y_data(ns, price_y)
    if price_y == (1,):
        assert len(y) == 6 * k + 6
    assert len(b) == 5 * (1 << (k - 1))
    if ns[0] <= 6:
        assert weights(ns) == compressed(ns)
    assert strong.least(h) == s
    assert dc.lift(False, s) == h[: k + 2]
    assert dc.decode(False, (h,)) == s + h
    assert wy.standard(y)
    if full:
        assert g.bt_standard(b)
        assert g.predict(y) == b
        assert g.invert(b) == y
    if price_y == "*":
        return
    assert ts.stable(False, h)
    z = g.yread(h)
    st = Scope().apply(z)
    assert st["discount"] == k and st["extra"] == k
    assert g.ywrite(z) == h
    if price_y == (1,):
        t = tuple(g.get(False).tree(u, 0) for u in z)
        a = g._decode(g.bwrite(t))
        assert a == compact(ns), ("compact", ns, show_bt(a))
        assert ph.low(a[1:], True) == a[1:]
        assert ph.deflate(a) == b, ("outer", ns)
        if full:
            assert ph.inflate(b) == a


def audit(n=2, d=4, full_d=3):
    total = both = 0
    for k in range(1, d + 1):
        for rev in combinations_with_replacement(range(1, n + 1), k):
            ns = rev[::-1]
            try:
                check(ns, k <= full_d)
            except Exception:
                print("FAIL", ns, flush=True)
                raise
            both += int(k <= full_d)
            total += 1
        print(
            {
                "degrees": n,
                "depth": k,
                "total": total,
                "both": both,
                "BT": 5 * (1 << (k - 1)),
            },
            flush=True,
        )


def markers(n=2, d=3):
    count = 0
    for k in range(1, d + 1):
        for rev in combinations_with_replacement(range(1, n + 1), k):
            ns = rev[::-1]
            prev = None
            for y, b in [
                ((1,), ((),)),
                ((1, 1), ((), ())),
                ((1, 2), ((), g.bare(0))),
                (ts.epsilon(False, 2), ts.epsilon(True, 2)),
                pair(ns),
                ("*", "*"),
            ]:
                try:
                    check(ns, True, y, b)
                except Exception:
                    print("FAIL", ns, y, flush=True)
                    raise
                z = pair(ns, y, b)
                if prev is not None:
                    assert z[0] > prev[0] and z[1] > prev[1]
                prev = z
                count += 1
    print({"markers": count}, flush=True)


def branch(ns, count=4, both=True):
    ns = indices(ns)
    q, T = pair(ns, "*", "*")
    y = (1, 1)
    b = ((), ())
    z = ()
    assert wy.standard(q) and g.bt_standard(T)
    for j in range(count):
        y, b = pair(ns, y, b)
        z = tuple(blocks(ns, z))
        assert wy.step(q, j) == y
        assert bt_step(T, j) == z
        assert z < b < bt_step(T, j + 1)
        if both:
            assert g.predict(y) == b
            assert g.invert(b) == y
    return count


def branches(n=2, d=3, count=4, both=1):
    k = 0
    for size in range(1, d + 1):
        for deg in combinations_with_replacement(range(1, n + 1), size):
            k += branch(deg[::-1], count, both)
    print({"branches": k, "both": bool(both)}, flush=True)


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if args[:1] == ["audit"]:
        audit(*map(int, args[1:]))
    elif args[:1] == ["branches"]:
        branches(*map(int, args[1:]))
    elif args[:1] == ["markers"]:
        markers(*map(int, args[1:]))
    else:
        ns = tuple(map(int, args)) if args else (1, 1)
        y, b = pair(ns)
        print(*y, sep=",")
        print(show_bt(b))
