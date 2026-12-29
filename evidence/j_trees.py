"""枚举先序遍历，比较两个原生域、独立次序和末裸的所有几种复制方式。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from experimental import j_trees as j
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step


def depths(n, pre=()):
    yield pre
    if len(pre) < n:
        for d in range(1, (pre[-1] if pre else 0) + 2):
            yield from depths(n, pre + (d,))


def bare_cases(D, a, b, y, c, through):
    for p in range(len(b)):
        t = b + (((p, ()),),)
        if not bt_standard(t):
            continue
        z = j.bare(t, check=False)
        assert wy.standard(z), (D, a, p, z)
        c["bare"] += 1
        for n in range(through + 1):
            u = wy.step(z, n)
            if p == 0:
                assert u == y * (n + 1)
                assert j.invert(bt_step(t, n), check=False) == u
            elif max(a) == 1:
                assert u == j.invert(bt_step(t, n), check=False)
            elif p < len(a) or a[-1] == 1:
                assert u + (D + 4,) == j.invert(bt_step(t, n), check=False)
            else:
                level = j.block(D, a[-1])
                m = level.width * (n + 1) - 1
                # 对极长同父段，直接按商和余数算码。
                assert u == y[:-2] + (level.high,) * (n + 1)
                if m < 250:
                    assert u + (D + 4,) == j.invert(bt_step(t, m), check=False)
            c["bare_steps"] += 1


def worker(args):
    D, n, last, through = args
    c = Counter()
    prev_b = prev_y = ()
    levels = j.stages(D)
    for h in range(2, n + 1):
        i, level, _ = next(levels)
        assert i == h and level == j.block(D, h)
    for a in depths(n):
        t = j.tree(D, a, check=False)
        y = j.code(D, a, check=False)
        good = j.order(a)
        assert good == bt_standard(t) == wy.standard(y), (D, a, good, t, y)
        if not good:
            c["nonstandard"] += 1
            continue
        assert j.predict(y, check=False) == t
        assert j.invert(t, check=False) == y
        assert prev_y < y and prev_b < t
        c["standard"] += 1
        prev_y = y
        prev_b = t
        if len(a) <= last:
            bare_cases(D, a, t, y, c, through)
    return D, dict(c)


def run(D, n, last, through, jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for d, c in pool.map(worker, ((i, n, last, through) for i in range(1, D + 1))):
            print(d, c, flush=True)


if __name__ == "__main__":
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument("--degree", type=int, default=3)
    opt.add_argument("--length", type=int, default=6)
    opt.add_argument("--last", type=int, default=4)
    opt.add_argument("--through", type=int, default=3)
    opt.add_argument("--jobs", type=int, default=3)
    args = opt.parse_args()
    run(args.degree, args.length, args.last, args.through, args.jobs)
