"""从静态表示和原生语法两端检查单、双宿主字母表的标准性和一步实现。"""

from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from random import Random
from itertools import islice
from full import palette as p
from full import embedding as e
from low.native_bt import show_bt


def words(x, slots, base):
    yield ()
    if slots > 0:
        for a in range(x):
            for k in range(base):
                for suffix in words(a + 1, slots - 1, base):
                    if suffix and suffix[0][0] == a and suffix[0][1] > k:
                        continue
                    yield ((a, k),) + suffix


def forms(m, slots, base, prefix=((),)):
    yield prefix
    if m:
        for c in words(len(prefix), slots, base):
            yield from forms(m - 1, slots, base, prefix + (c,))


def walks(n):
    r = Random(79101)
    for _ in range(n):
        g = ((), ((0, r.randrange(3, 11)),))
        for j in range(18):
            if not g:
                break
            yield g
            g = p.step(g, r.choice((0, 1, 1, 1, 2, 3)) if j else r.randrange(1, 5))
            if len(g) > 19:
                g = g[: r.randint(3, 19)]
            if g and g[-1] and (len(g[-1]) > 12 or r.random() < 0.3):
                g = g[:-1] + (g[-1][: r.randint(1, min(len(g[-1]), 12))],)


def verify(args):
    cases, sampled = args
    c = Counter()
    for g in cases:
        b = p.decode(g)
        valid = p.standard(g)
        if valid != e.bt_standard(b) or sampled and not valid:
            raise AssertionError(("标准性", g, show_bt(b)))
        if not valid:
            c["invalid"] += 1
            continue
        c["valid"] += 1
        if not b[-1]:
            continue
        q = g[-1][-1][1]
        if not q:
            c["bare"] += 1
        elif q % 2:
            c["single"] += 1
        else:
            c["double"] += 1
        for n in range(3):
            x = p.step(g, n)
            steps = p.realization(g, n)
            if p.replay(b, steps) != p.decode(x) or not p.standard(x):
                raise AssertionError(("取支", n, g, x, steps))
            c["branches"] += 1
            c["steps"] += len(steps)
    return c


def run(items, jobs, walk):
    it = iter(items)

    def split():
        while batch := list(islice(it, 60)):
            yield batch, walk

    c = Counter()
    with ProcessPoolExecutor(jobs) as pool:
        for v in pool.map(verify, split()):
            c += v
    print(dict(c), flush=True)


if __name__ == "__main__":
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument("--length", type=int, default=3)
    opt.add_argument("--slots", type=int, default=2)
    opt.add_argument("--letters", type=int, default=3)
    opt.add_argument("--paths", type=int, default=50)
    opt.add_argument("--jobs", type=int, default=3)
    a = opt.parse_args()
    run(forms(a.length, a.slots, a.letters), a.jobs, False)
    run(set(walks(a.paths)), a.jobs, True)
