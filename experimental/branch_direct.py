"""向带不同完整低片的顶价表中加入强列，直接筛选标准 BT 样本。"""

from .branch import *
from low.native_bt import _word, _prefix, show_bt, bt_step
from full.embedding import bt_standard
from collections import Counter
from random import Random


def row(x, n):
    return ((x, ()),) * n


def move(v, z, u):
    return tuple(tuple((u if not p else p - 1 + z, move(h, z, u)) for p, h in c) for c in v)


def put(t, x, labels):
    for l in labels:
        q = len(t)
        t += (K(x, q),)
        for d in l:
            t += (bare(q, x),) + move(d[1:], len(t), x)
    return t


def variants(n=750, seed=318):
    rng = Random(seed)
    group = [(4,), (4, 5), (4, 6), (4, 7), (4, 8), (4, 9), (4, 9, 14), op.EY, op.FY, op.FY + (16,)]
    low = sorted(translate(v) for v in group)
    for _ in range(n):
        m = rng.randrange(1, 4)
        tags = [tuple(sorted(rng.choices(low, k=rng.randrange(1, 3)), reverse=True))]
        tags.extend(
            tuple(sorted(rng.choices(low, k=rng.randrange(2)), reverse=True)) for _ in range(m - 1)
        )
        tags = tuple(sorted(tags, reverse=True))
        t = put(((),), 0, tags)
        if not bt_standard(t):
            continue
        yield t
        for _ in range(rng.randrange(1, 4)):
            x = len(t)
            h = sorted(
                rng.choices([(), (bare(x),), (bare(x), bare(x))], k=rng.randrange(1, 4)),
                reverse=True,
            )
            c = (
                row(0, rng.randrange(3, 8))
                if rng.randrange(2) or not h[0]
                else tuple((0, v) for v in h)
            )
            a = t + (c,)
            if not bt_standard(a):
                continue
            t = a
            yield t
            rel = tags if rng.randrange(2) else (rng.choice(tags),)
            a = put(t, x, rel)
            if bt_standard(a):
                yield a
                t = a
            z = len(t)
            d = rng.choice(
                (
                    row(x, rng.randrange(3, 8)),
                    bare(x, x, 0),
                    bare(x, 0, 0),
                    ((x, (bare(z, 0),)),),
                    ((x, (bare(z),)),),
                )
            )
            a = t + (d,)
            if bt_standard(a):
                yield a
                t = a
        for _ in range(rng.randrange(1, 4)):
            if len(t) <= 2:
                break
            t = bt_step(t, rng.randrange(1, 3))
            if len(tuple(_word(t))) > 80:
                t = _prefix(t, rng.randrange(20, 64))
            if len(t) > 2:
                yield t


def trial(n=600, seed=281):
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
