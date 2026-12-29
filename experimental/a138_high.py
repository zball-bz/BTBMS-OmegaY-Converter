"""混合的同源 η 分叉、整宽外根与更高直接孩子。"""

from .alias138 import *
from full.embedding import bt_standard
from low.native_bt import show_bt, bt_step, _word, _prefix
from collections import Counter
from random import Random


def row(x, n):
    return ((x, ()),) * n


def word(z, x, q, a, b):
    return ((q, (bare(z, x),)),) + row(q, a) + row(x, b)


def corpus(n, seed):
    rng = Random(seed)
    for _ in range(n):
        k = rng.randrange(2, 8)
        b = ((), K(0, 1) + row(0, k))
        x = 0
        old = [(1, k)]
        for _ in range(rng.randrange(3, 11)):
            q, i = old[-1] if rng.randrange(3) else rng.choice(old)
            j = rng.randrange(i + 1)
            z = len(b)
            m = rng.randrange(i + 1 - j)
            c = word(z, x, q, j, m)
            if rng.randrange(4) == 0:
                c = rng.choice(
                    (
                        row(q, rng.randint(1, 4)),
                        K(q, z) + row(q, rng.randrange(4)),
                        bare(q, q, x),
                        bare(q) + K(x, z) + row(x, i),
                    )
                )
            t = b + (c,)
            if not bt_standard(t):
                continue
            yield t
            b = t
            old.append((z, j + m))
            if rng.randrange(4) == 0:
                m = rng.randint(1, k)
                t = b + (K(z, z + 1) + row(z, m),)
                if bt_standard(t):
                    b = t
                    x = z
                    old = [(z + 1, m)]
                    yield b
        for _ in range(2):
            b = bt_step(b, rng.randrange(1, 3))
            if len(tuple(_word(b))) > 85:
                b = _prefix(b, rng.randrange(20, 69))
            if len(b) < 2:
                break
            yield b


def trial(n=1400, seed=923):
    d = {}
    c = Counter()
    for v in corpus(n, seed):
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
