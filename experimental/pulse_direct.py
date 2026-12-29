from .pulse import *
from low.native_bt import show_bt, bt_step, _prefix, _word
from full.embedding import bt_standard
from random import Random
from collections import Counter


def row(x, n):
    return ((x, ()),) * n


def fan(f, x, n):
    return bare(f) + row(x, n - 1)


def build_k(t, x, blocks):
    for k in blocks:
        z = len(t)
        t += (K(x, z),)
        if k:
            t += (fan(z, x, k),)
    return t


def variants(n=1800, seed=135):
    rng = Random(seed)
    for _ in range(n):
        m = rng.randrange(3, 7)
        ks = [m] + sorted(
            rng.choices([0, 2] + list(range(3, m + 1)) * 4, k=rng.randrange(4)), reverse=True
        )
        t = build_k(((),), 0, ks)
        if not bt_standard(t):
            continue
        yield t
        x = 0
        if rng.randrange(2) and ks[-1] >= 3:
            x = len(t) - 1
        for _ in range(rng.randrange(2, 6)):
            y = len(t)
            if rng.randrange(4) == 0:
                a = build_k(
                    t,
                    x,
                    sorted(rng.choices(list(range(2, m + 2)), k=rng.randrange(1, 3)), reverse=True),
                )
                u = y + 1
            else:
                prices = [
                    (),
                    (bare(y),),
                    (bare(y), bare(y)),
                    (bare(y), bare(y + 1)),
                    (bare(y), bare(y + 1, y + 1)),
                ]
                for r in range(x):
                    prices.extend([(bare(y, r),), (bare(y, r, r),)])
                h = rng.choices(prices, k=rng.randrange(1, 4))
                c = tuple((x, w) for w in sorted(h, reverse=True))
                if rng.randrange(2) == 0 or not c[0][1]:
                    c = row(x, rng.randrange(3, 9))
                a = t + (c,)
                u = y
                if rng.randrange(3):
                    a = build_k(a, u, ks if rng.randrange(2) else [rng.randrange(3, m + 1)])
            if not bt_standard(a):
                continue
            t = a
            if rng.randrange(3):
                x = u
            yield t
        for i in range(rng.randrange(2, 5)):
            v = bt_step(t, rng.randrange(1, 3))
            if len(tuple(_word(v))) > 79:
                v = _prefix(v, rng.randrange(23, 65))
            if len(v) < 3:
                break
            t = v
            yield t


def trial(n=840, seed=93):
    d = {}
    c = Counter()
    for v in variants(n, seed):
        if not ep.fe.is_epsilon(v):
            continue
        for b in dc.encode(True, v):
            if not op.FB <= b <= B1:
                continue
            h = s.rename(True, b, {e: s.epsilon(True, i) for i, e in enumerate(s.leaves(True, b))})
            if h in d:
                continue
            try:
                y = translate(h, True)
                assert translate(y) == h
            except:
                print("FAIL", show_bt(v), h, flush=True)
                raise
            d[h] = y
            c["self"] += s.stable(True, dc.tree(True, h).head)
            c["n"] += 1
            c["leaves"] += bool(s.leaves(True, h))
    assert [d[t] for t in sorted(d)] == sorted(set(d.values()))
    return c


if __name__ == "__main__":
    print(trial())
