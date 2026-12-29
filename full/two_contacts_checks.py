"""从两个端点各自取原生后裔，核对两行接触及本名记号的隔离。

两个系统在这里独立下降，只计访问次数。不把同一支号下的两点当作等秩。
"""

from __future__ import annotations

from collections import Counter
from random import Random

from low.native_bt import _word, _prefix, bt_step

from full import weak_y as wy
from full.two_contacts import Y_TOP, BT_TOP


def names(g):
    for c in g:
        for p, h in c:
            yield p
            yield from names(h)


def check_bt(t, stats, start=0):
    active = set()
    private = set()
    for x, c in enumerate(t, start):
        for j, (p, h) in enumerate(c):
            if p in private:
                raise AssertionError("BT 后文用到记号内部")
            if p in active:
                stats["activeB"] += 1
                if j:
                    stats["secB"] += 1
                if j > 1 or any(k for _, k in c[:j+1]):
                    raise AssertionError("BT 付款超过两行")
            if not h:
                continue
            if any(i in active or i in private for i in names(h)):
                raise AssertionError("内部附高使用本层宿主或私名")
            own = (
                p >= start
                and h == (((x, ()), (p, ())),)
                and len(t[p-start]) == 2
                and not any(k for _, k in t[p-start])
            )
            if own:
                q = t[p-start][1][0]
                if p + 1 != x or len(c) != 1 or q < start:
                    raise AssertionError("本名记号不独立，或进入了虚拟内表")
                stats["marksB"] += 1
                active.add(p)
                private.add(x)
            else:
                check_bt(h, stats, x + 1)


def check_y(y, stats):
    rows = wy.rows(y)
    a = wy.encode(y)
    active = {}
    private = set()
    for j, c in enumerate(rows):
        if (
            j >= 3
            and len(c) == 2
            and c[0][1] == j - 1
            and c[1][1] == j - 3
            and len(rows[j-3]) == 2
            and len(rows[j-1]) == 4
            and len(rows[j-2]) == 4
            and rows[j-1][-1][0] == wy.extend((), j-3, 1)
            and rows[j-2][-1][0] == wy.extend((), j-3, 1)
        ):
            p = j - 3
            q = rows[p][1][1]
            active[p] = wy.extend((), q, 0)
            stats["marksY"] += 1
            private.update((p + 1, p + 2, p + 3))
            continue
        for k, (h, p) in enumerate(c):
            if p in private:
                raise AssertionError("Y 后文用到记号内部")
            if p in active:
                stats["activeY"] += 1
                if k:
                    stats["secY"] += 1
                if k > 1 or h > active[p]:
                    raise AssertionError("Y 付款超过低行界")
            if any(i in active or i in private for i, _ in wy.pairs(h)):
                raise AssertionError("实事件地址含旧宿主或私名")
        if any(a[j][p] > h for p, h in active.items()):
            raise AssertionError("Y 祖先分量越过第二行")


def run(seed):
    rng = Random(seed)
    stats = Counter()
    for _ in range(80):
        y, b = Y_TOP, BT_TOP
        for _ in range(30):
            n = rng.choice((0, 1, 1, 2, 2, 3, 4, 6))
            if len(y) <= 4 or len(b) < 3:
                break
            y = wy.step(y, n, check=False)
            b = bt_step(b, n)
            if len(y) > 80:
                y = y[:rng.randrange(13, 80)]
            if len(b) > 45:
                b = b[:rng.randrange(7, 45)]
            if sum(1 for _ in _word(b)) > 220:
                b = _prefix(b, rng.randrange(14, 180))
            check_y(y, stats)
            check_bt(b, stats)
            stats["rounds"] += 1
    return stats


if __name__ == "__main__":
    import argparse
    from multiprocessing import Pool

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=1)
    opts = parser.parse_args()
    seeds = range(570, 570 + opts.seeds)
    if opts.jobs > 1:
        with Pool(opts.jobs) as pool:
            print(sum(pool.map(run, seeds), Counter()))
    else:
        print(sum(map(run, seeds), Counter()))
