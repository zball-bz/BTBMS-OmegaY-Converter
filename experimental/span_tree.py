from .span import *
from low.native_bt import _word, _prefix, show_bt, bt_step
from full.embedding import bt_standard
from random import Random
from collections import Counter


def row(x, n):
    return ((x, ()),) * n


def tree(rng):
    if not rng.randrange(4):
        return ()
    words = []
    for _ in range(1 + rng.randrange(3)):
        v = ()
        for i in range(rng.randrange(3)):
            v = (v,) * (rng.randrange(2) + 1)
        words.append(v)
    return tuple(sorted(words, reverse=True))


def grow(t, x, u, words):
    for v in words:
        q = len(t)
        t += (bare(u) + K(x, q) + bare(x),)
        t = grow(t, x, q, v)
    return t


def vari(n, seed):
    rng = Random(seed)
    for _ in range(n):
        words = tree(rng)
        t = grow(((), K(0, 1) + bare(0)), 0, 1, words)
        assert bt_standard(t)
        yield t
        x = 0
        for i in range(2 + rng.randrange(5)):
            z = len(t)
            q = rng.randint(x + 1, z - 1)
            q = rng.choice([x + 1, q, z - 1])
            if t[q][0][0] == x and t[q] != K(x, q) + bare(x):
                continue
            c = rng.choice(
                [
                    bare(q, x),
                    bare(q),
                    bare(q) + row(x, rng.randint(2, 7)),
                    bare(q) + K(x, z),
                    row(x, 3),
                    ((x, (bare(z),)),),
                ]
            )
            v = t + (c,)
            if not bt_standard(v):
                continue
            yield v
            t = v
            if rng.randrange(2):
                p = len(t)
                u = grow(t + (K(z, p) + bare(z),), z, p, rng.choice([words, tree(rng), ()]))
                if bt_standard(u):
                    yield u
                    t = u
                    x = z
        for i in range(2):
            t = bt_step(t, rng.randrange(1, 3))
            if len(tuple(_word(t))) > 83:
                t = _prefix(t, rng.randrange(16, 72))
            if len(t) < 3:
                break
            yield t


def trial(n=1200, seed=643):
    d = {}
    c = Counter()
    for v in vari(n, seed):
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
