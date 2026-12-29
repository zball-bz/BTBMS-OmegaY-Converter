"""生成沿右路多次变价、重复，以及在重复以后恢复严格升价的例子。"""

from collections import Counter
from random import Random

from experimental import right_plateau as rp
from full.normal_y import normalize
from low.bridge import to_BT
from low.native_bt import reachable


def group_count(T):
    q = len_count = 0
    prev = None
    for R in rp.route(T):
        v = R[-1][0]
        if v == prev:
            if not q:
                len_count += 1
            q += 1
        else:
            q = 0
        prev = v
    return len_count


def random_words(rng, length, maxd):
    start = rng.randrange(maxd + 1)
    V = tuple(
        sorted(
            (start,) + tuple(rng.randint(0, start) for _ in range(rng.randrange(3))),
            reverse=True,
        )
    )
    if start == 0:
        V = (0, 0, 0)
    words = [V]
    for i in range(length):
        V = V + (0,)
        words += [V] * rng.randint(2, 4)
        if i + 1 < length and rng.random() < 0.3:
            v = rng.randint(1, maxd + 1)
            p = next((i for i, u in enumerate(V) if u < v), len(V))
            V = V[:p] + (v,)
            words.append(V)
        if i + 1 < length and rng.random() < 0.3:
            V = V + (0,)
            words.append(V)
    if rng.random() < 0.65:
        v = rng.randint(0, maxd + 1)
        p = next((i for i, u in enumerate(V) if u < v), len(V))
        V = V[:p] + (v,)
        words.append(V)
    return words


def make(words, rng, rich, low=False):
    t = []
    L = max(w[0] for w in words)
    for i, W in enumerate(words):
        label = (1,) if low else (L + len(words) - i + 1,)
        H = ((label, ()),) * (len(words) - i if low else 1)
        if rich and not low:
            u = rng.randrange(L + 1, L + len(words) - i + 1)
            if rng.randrange(2):
                H += (((u,), (((u, 0), ()),)),)
            else:
                H += (((u, 0, 0), ()),)
        t.append((H, W))
    return rp.path(t)


def samples(rng, n, m, d):
    for _ in range(n):
        W = random_words(rng, rng.randint(1, m), d)
        for rich in (False, True):
            t = make(W, rng, rich)
            D = t[0][0][0] - 1
            yield t, None, 0
            yield t, D, 0 if rng.randrange(2) else D


def check_shape(o, z, n, s):
    if o.inner:
        actual = rp.w.step(o.raw(), n, check=False)
        assert z.real() == actual
        assert reachable(o.bt(), rp.gr.decode(z.B))
    else:
        assert rp.w.step(o.y(), n) == z.y and reachable(o.bt(), z.b)
    s["initial"] += 1


def test(count=17, m=2, d=2, steps=11, seed=781):
    rng = Random(seed)
    s = Counter()
    seen = {}
    for T, D, a in samples(rng, count, m, d):
        try:
            o = rp.Right(T, D, a)
        except ValueError:
            s["skip"] += 1
            continue
        b = o.bt()
        y = o.y()
        if not o.inner or max(y) < 10**10:
            assert normalize(o.raw()) == y
        assert rp.translate(y) == b and rp.translate(b, True) == y
        if y in seen:
            assert seen[y] == b
        seen[y] = b
        s["inner" if o.inner else "outer"] += 1
        s["groups"] += group_count(T)
        s["multi"] += int(group_count(T) > 1)
        s["post"] += int(o._lay()[2] is None)
        n = rng.randint(0, 2)
        full = max(y) < 100000 and len(y) <= 22 and len(T) <= 10
        f = o.branch(n, check=full)
        if full:
            check_shape(o, f, n, s)
        else:
            f.check()
        for i in range(steps):
            if not f.y:
                break
            oracle = f.real() if o.inner else f.y
            k = (
                rng.choice((0, 0, 1, 2))
                if len(oracle) < 26 and max(oracle) < 10**6
                else 0
            )
            if o.inner:
                f, kind = f.move(k, check=full and i < 1)
                s[kind] += 1
            else:
                f = f.step(k)
            s["moves"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    for j in range(1, m + 1):
        for last in (False, True):
            V = (0, 0, 0)
            W = [V]
            for i in range(j):
                V = V + (0,)
                W.extend([V, V])
            if last:
                W += [V + (0,)]
            z = rp.Right(make(W, rng, False, True))
            assert to_BT(z.y()) == z.bt()
            s["low"] += 1
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
