"""穷举短直接树，核对相邻上确界的两个真实支及有限邻界。"""

from bisect import bisect_left
from collections import Counter
from random import Random

from experimental import direct_bounds as db
from experimental import lifted_bounds as I
from experimental.lifted_tree import LiftedTree
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step


def data(d, a, width, edges=()):
    limit = (a or d) + 1
    for p in db._candidates(edges):
        for k in range(limit + 1):
            u = db._trial(edges, p, k)
            if u is None or u.rows[0][0] > (limit,):
                continue
            z = LiftedTree(d, u.rows, a)
            yield z
            if len(edges) + 2 < width:
                yield from data(d, a, width, edges + ((p, k),))


def cut(d, a, z, s):
    edges = db._edges(z)
    p, k = edges[-1]
    if not p or k:
        return None
    t = I.pole(d, a, z.rows)
    assert w.standard(t.y()) and bt_standard(t.bt())
    for j in range(3):
        rows = db._tree(db._repeat(edges[:-1], p, j)).rows
        assert w.step(t.y(), j) == LiftedTree(d, rows, a).y()
        rows = db._tree(db._repeat(edges[:-1], p, j + t.offset)).rows
        assert bt_step(t.bt(), j) == LiftedTree(d, rows, a).bt()
    s["cuts"] += 1
    s["offset"] += t.offset
    return t


def test(dmax=2, width=5, reps=40, seed=887):
    rng = Random(seed)
    s = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            top = I.ceiling(d, a)
            records = []
            for u in data(d, a, width):
                s["trees"] += 1
                rec = I.direct(u)
                records.append(rec)
                L = cut(d, a, u.source, s)
                if L:
                    records.append(L)
            records.append(top)
            records.sort(key=lambda x: x.y())
            for p, q in zip(records, records[1:]):
                assert p.y() < q.y() and p.bt() < q.bt(), (p, q)
            for bs in (False, True):
                t = [r.at(bs) for r in records]
                for rec in records:
                    assert I.translate(rec.at(bs), bs, check=False) == rec.at(not bs)
                for _ in range(reps):
                    x = rng.choice(t)
                    for j in range(3):
                        if not x:
                            break
                        x = (bt_step if bs else w.step)(x, rng.randrange(3))
                        box = I.bounds(x, bs, d, a, check=False)
                        i = bisect_left(t, x)
                        assert box.above and x <= box.above.at(bs) <= t[i]
                        if box.below:
                            assert box.below.at(bs) <= x
                        if i:
                            assert box.below and box.below.at(bs) >= t[i - 1]
                        s["trials"] += 1
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
