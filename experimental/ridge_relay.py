"""第二次数串的双向端点和物理检验。证明稿见 ridge_profile_lower.md。"""

from __future__ import annotations

from collections import Counter
from itertools import combinations_with_replacement
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step

from .ledge_v_port import _fire, _lower, _match, _run, _shift
from .ridge_profile import edge, target
from .strong_anchors import K


def _validate(d, ds, plus):
    if not ds or not plus and not ds[-1]:
        raise ValueError("要求非空第二次数串，负号版本的末次还应为正")
    if d < 1 or ds[0] > d or tuple(sorted(ds, reverse=True)) != ds:
        raise ValueError("第二次数串须为不增串，且不超过正次数 d")


def to_bt(y):
    """只读最高行和第二对，核对全形后给出对应 BT 项。"""
    y = tuple(y)
    if len(y) < 3 or y[0] != 1 or y[1] < 4:
        raise ValueError("不在第二次数族中")
    d = y[1] - 3
    c = w.encode(y)[-1]
    if any(len(h) != 3 for h in c[1:]):
        raise ValueError("末列形状不符")
    ds = tuple(w.degree(h) for h in c[1:])
    plus = c[0] == w.extend((), 0, d + 1)
    _validate(d, ds, plus)
    if edge(d, ds, plus=plus) != y:
        raise ValueError("前缀不符")
    return target(d, ds, plus=plus)


def to_y(b):
    if len(b) != 2 or b[0] or len(b[1]) < 3:
        raise ValueError("不在第二次数族中")
    h = tuple(a for p, a in b[1])
    d = len(h[0]) - 1
    plus = not h[-1]
    ds = tuple(map(len, h[2:-1] if plus else h[2:]))
    _validate(d, ds, plus)
    if target(d, ds, plus=plus) != b:
        raise ValueError("付费形状不符")
    return edge(d, ds, plus=plus)


def modes(d, ds, i):
    """第 i 段见证的两笔移低。i 从 1 起；末零段检验前一价的静态门。"""
    m = len(ds)
    assert m >= i >= 1
    width = m + 1
    y = _run(edge(d, ds), 5)[: 5 * width + 2]
    a = w.encode(y[:-1])
    y = y[:-1] + (y[-2] + 2,)
    f = tuple(range(len(a)))
    p = 2 * width
    g = p + i
    s = 3 * width
    high = w.extend((), p, d + 1)
    low = w.extend((), p, d)
    keys = (low,) + tuple(w.extend(high, p + j, e) for j, e in enumerate(ds, 1))
    assert a[g][p] == high and a[-1][p] == low
    assert all(a[-1][p + j] == keys[j] for j in range(1, m + 1))
    gate = w.extend(keys[i], s, ds[i - 1] - 1) if ds[i - 1] else keys[i - 1]
    moves = 4 + ds.count(d)
    x = len(y) - 1
    step = x - w.cut(y, check=False)[2]
    rail = [x + i * step for i in range(moves + 1)]
    y = _run(y, moves + 1)[: rail[-1] + 1]

    def prepare(c, u, h):
        nonlocal y, a, f, rail
        _match(a, y, f)
        cut = _lower(y, f[c], f[u], _shift(h, f))
        stride = rail[-1] - f[c]
        a = _fire(a, c, u, h)
        f = f[:u] + tuple(j + stride for j in f[c:])
        rail = [j + stride for j in rail[:-1]]
        y = _run(cut, 1)[: rail[-1] + 1]

    old = len(a) - 1
    prepare(g, old, keys[i])
    assert a[old][p] == high
    assert a[old][s] >= gate
    prepare(p, old, high)
    assert a[old][p] == low and a[old][s] >= gate
    for j in range(i):
        assert a[old][p + j] >= keys[j]
        assert a[-1][p + j] >= keys[j]
    assert a[-1][s] >= gate
    base = old
    for j in range(2 + ds.count(d)):
        assert a[old + 1][old] == w.extend((), old, d + 1)
        prepare(old, old + 1, w.extend((), old, d + 1))
        old += 1
    _match(a, y, f)
    for j in range(base, old):
        assert a[-1][j] >= w.extend((), j, d)
        assert a[old][j] >= w.extend((), j, d)
    assert a[-1][s] >= gate
    assert all(a[-1][p + j] >= keys[j] for j in range(i))
    return len(y)


def physical(d, ds, rng, rounds=10):
    stats = Counter()

    def cost(x, p):
        return (K(x, x) * d + K(x, p),) + tuple(K(x, x) * v for v in (d,) + ds)

    def full(x):
        return tuple((x - 1, h) for h in cost(x, x - 1))

    def scan(f, st, r, depth=0):
        stack = list(st)
        for i, c in enumerate(f):
            x = len(stack)
            count = 0
            while i + count + 1 < len(f) and f[i + count + 1] == full(x + count + 1):
                count += 1
            assert count <= r
            closed = not c or len(c) == 1 and not c[0][1]
            first = int(bool(c and not c[0][1]))
            old = count if closed else stack[c[first][0]][1]
            assert count <= old
            stack.append((count, old))
            v = ()
            for j, (p, h) in enumerate(c):
                while v and v[-1] < h:
                    v = v[:-1]
                v += (h,)
                cap = cost(x, p)
                assert v <= cap
                stats["slots"] += 1
                if v == cap:
                    assert j + 1 == len(c) and count < stack[p][0]
                    stats["full"] += 1
                    stats["inner"] += int(depth > 0)
                    stats["mixed"] += int(c != tuple((p, t) for t in cap))
                if h:
                    scan(h, stack, r, depth + 1)

    for n in range(rounds):
        limit = 1 + n % 5
        b = bt_step(target(d, ds), limit)
        for k in range(18):
            if not b:
                break
            stats["tables"] += 1
            scan(b, (), limit)
            b = bt_step(b, rng.choice([0, 0, 1, 1, 2, 3]))
            cap = len(tuple(_word(b)))
            if cap > 1500:
                break
            if cap > 174 or cap > 10 and rng.random() < 0.18:
                b = _prefix(b, rng.randrange(max(2, cap // 5), cap))
    return stats


def verify(degrees=3, width=3, rounds=5, depth=2):
    rng = Random(5132)
    counts = Counter()
    for d in range(1, degrees + 1):
        for size in range(1, width + 1):
            for reversed_ds in combinations_with_replacement(range(d + 1), size):
                ds = reversed_ds[::-1]
                for positive in (False, True):
                    if not positive and ds[-1] == 0:
                        continue
                    y, b = edge(d, ds, plus=positive), target(d, ds, plus=positive)
                    assert w.standard(y) and bt_standard(b)
                    assert to_bt(y) == b and to_y(b) == y
                    counts["pairs"] += 1
                    if not positive:
                        for n in (1, 2, 3):
                            a = to_bt(w.step(y, n))
                            assert bt_step(b, n) < a <= bt_step(b, n + 1)
                counts.update(physical(d, ds, rng, rounds))
                if size <= depth and d <= 3:
                    for j in range(1, size + 1):
                        length = modes(d, ds, j)
                        counts["ports"] += 1
                        counts["static" if ds[j - 1] == 0 else "positive"] += 1
                        counts["longest"] = max(length, counts["longest"])
    return counts


if __name__ == "__main__":
    import sys

    print(verify(*map(int, sys.argv[1:])))
