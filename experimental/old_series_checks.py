"""多段共同上界的直接检查。"""

from collections import Counter
from random import Random

from experimental.old_root_series import Cell, Series, simple, verify
from experimental.old_root_tree import branch


def trials(d, short, m, seed=3471):
    rng = Random(seed + d)
    stats = Counter()
    for it in range(m):
        seq = tuple(
            sorted(
                [
                    (rng.randint(0, d), rng.randrange(3))
                    for _ in range(rng.randint(2, 4))
                ],
                reverse=True,
            )
        )
        tail = it % 3
        n = rng.randrange(3) if tail else 0
        t = simple(d, seq, short=short)
        s = t.start(tail=tail, n=n, check=it % 15 == 0)
        hist = []
        for k in range(60):
            if not s.y:
                break
            h = (
                0
                if len(s.y) > 26 or s.y[-1] > 1000000
                else rng.choice([0, 0, 0, 0, 1, 1, 2])
            )
            hist.append(h)
            try:
                if short and len(s.y) >= 6 and s.cold(s.S, len(s.y) - 5):
                    stats["wake"] += 1
                s, kind = s.move(h, check=it % 15 == 0)
                stats[kind] += 1
            except Exception:
                print("出错", d, short, seq, tail, n, hist, s.y, s.grades, flush=True)
                raise
    return stats


def mixed():
    n = 0
    for d in range(1, 4):
        for j in range(d):
            for short in [False, True]:
                s = Series(d, (Cell(d, branch(d, 0)), Cell(j, branch(d, 1, j))), short)
                t = s.start(check=True)
                for k in (1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1):
                    t, kind = t.move(k)
                    n += 1
    return n


def run(m=24):
    print("入口", verify(), flush=True)
    print("嵌套", mixed(), flush=True)
    c = Counter()
    for d in range(4):
        for short in [False, True]:
            a = trials(d, short, m)
            print(d, short, a, flush=True)
            c.update(a)
    return sum(c.values()) - c["wake"], c


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
