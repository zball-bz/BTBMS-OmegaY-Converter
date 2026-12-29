from .pulse import *
from low.native_bt import _word, _prefix, show_bt, bt_step
from full.embedding import bt_standard
from random import Random
from collections import Counter


def row(x, n):
    return ((x, ()),) * n


def examples(n, seed):
    rng = Random(seed)
    for _ in range(n):
        k = rng.randint(1, 5)
        t = ((),) + tuple(K(i, i + 1) for i in range(k))
        high = k - 1
        points = list(range(k + 1))
        for _ in range(rng.randint(4, 9)):
            a = len(t)
            x = rng.choice((a - 1, a - 1, high, rng.choice(points)))
            if not 0 <= x < a:
                continue
            g = max(0, min(x - 1, high))
            prices = [(), (bare(a),), (bare(a), bare(a)), (bare(a, g),)]
            p = rng.choice((g, 0, rng.choice(range(g + 1))))
            modes = [
                row(x, rng.randint(2, 5)),
                bare(x, p, p),
                ((x, (bare(a, g),)),),
                ((x, (bare(a, p),)),) + row(x, rng.randint(1, 4)),
                tuple(
                    (x, v) for v in sorted(rng.choices(prices, k=rng.randint(1, 4)), reverse=True)
                ),
                bare(x) + ((p, (bare(a, p),)),),
                K(x, a),
            ]
            c = rng.choice(modes)
            u = t + (c,)
            if not bt_standard(u):
                continue
            points.append(a)
            if c == K(x, a):
                high = x
            t = u
            yield t
        for _ in range(rng.randint(2, 5)):
            t = bt_step(t, rng.randrange(1, 3))
            if len(tuple(_word(t))) > 76:
                t = _prefix(t, rng.randrange(26, 75))
            if len(t) < 3:
                break
            yield t


def trial(n=800, seed=935):
    d = {}
    c = Counter()
    for v in examples(n, seed):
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
