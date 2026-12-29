"""开高直接树的双向语法、直接起点和任意后继的有限抽样。"""

from collections import Counter
from random import Random

from experimental import direct_checks as dc
from experimental import direct_words as dt
from experimental import lifted_cover
from experimental.lifted_tree import LiftedTree
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize


def inputs(rng, count, d, a):
    out = set()
    for y in dc.probes(rng, count, (a or d) + 1):
        if y in out:
            continue
        out.add(y)
        z = dt.read(y)
        limit = a or d
        if z.rows[0][0] > (limit + 1,):
            continue
        yield z


def crossing():
    from experimental.lifted_cover import init

    z = LiftedTree(2, (((2,), ()), ((0,), (((0, 0, 0), ()),))), 1)
    p = init(z, 2, 1)
    path = (
        0,
        0,
        1,
        0,
        1,
        0,
        2,
        2,
        0,
        0,
        1,
        0,
        1,
        0,
        0,
        1,
        0,
        2,
        0,
        0,
        0,
        1,
        0,
        1,
        2,
        0,
        0,
        0,
        1,
        0,
        0,
        2,
    )
    for i, n in enumerate(path):
        p, _ = p.move(n, boot=i == 0, check=True)
    assert p.owner(15) == p.owner(20) == 6
    assert p.U[15].rows == p.U[20].rows == (((2,), ()),)


def test(count=200, dmax=2, steps=22, seed=341):
    crossing()
    rng = Random(seed)
    totals = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            known = {}
            for z in inputs(rng, count, d, a):
                q = LiftedTree.from_direct(d, z, a)
                b = q.bt()
                y = q.y()
                assert w.standard(y) and bt_standard(b)
                assert normalize(q.raw()) == y
                for mode in (False, True):
                    assert LiftedTree.read(mode, q.at(mode)) == q
                known[y] = (z.rows, b)
                totals["terms"] += 1
                totals["nonleaf"] += int(any(e for _, e in z.rows))
                t = lifted_cover.init(q, d, a)
                assert t.real() == q.raw()
                history = []
                for i in range(steps):
                    if not t.y:
                        break
                    n = (
                        rng.choice((0, 0, 0, 1, 1, 2))
                        if len(t.y) < 19 and len(t.real()) < 36 and max(t.y) < 10**6
                        else 0
                    )
                    history.append(n)
                    check = i == 0 or totals["terms"] % 17 == 0 or i < 5
                    try:
                        t, kind = t.move(n, boot=i == 0, check=check)
                    except Exception:
                        print(q, history, t.y, t.f, t.U, flush=True)
                        raise
                    totals["steps"] += 1
                    if check:
                        totals["full_check"] += 1
                    if kind != "drop":
                        totals[kind] += 1
            keys = sorted(known)
            for x, y in zip(keys, keys[1:]):
                p, b = known[x]
                q, c = known[y]
                assert p < q and b < c
    print(dict(totals))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
