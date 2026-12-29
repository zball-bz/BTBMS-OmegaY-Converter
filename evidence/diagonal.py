"""取弱降次数串，独立按真实原生步检验对角公式。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations_with_replacement

from experimental.diagonal import Point, verify
from full import weak_y as wy
from full.embedding import bt_standard


def check_one(args):
    old_y = old_b = ()
    v, through, generic = args
    count = Counter()
    for n in range(through + 1):
        p = Point(v, n)
        y, b = p.y(), p.bt()
        if not wy.standard(y) or not bt_standard(b):
            raise AssertionError(("原生标准性", p, y, b))
        if Point.from_y(y) != p or Point.from_bt(b) != p:
            raise AssertionError(("参数回读", p))
        if generic:
            from experimental.all_degrees import predict

            if predict(y, check=False) != b:
                raise AssertionError(("一般投影", p))
        if n:
            if not (old_y < y and old_b < b):
                raise AssertionError(("严格性", p))
        old_y, old_b = y, b
        count["pairs"] += 1
        if v:
            _, _, k, exact = verify(v, n)
            count["branches"] += 1
            if exact:
                count["exact"] += 1
            count["offset" + str(k - n)] += 1
    return v, old_y, old_b, count


def run(degree=4, length=3, through=3, jobs=1, generic=False):
    if min(degree, length, through) < 0 or jobs < 1:
        raise ValueError("检查范围有误")
    levels = sorted(
        ds[::-1]
        for r in range(length + 1)
        for ds in combinations_with_replacement(range(degree + 1), r)
    )
    tasks = [(v, through, generic) for v in levels]
    count = Counter()
    last_y = last_b = ()
    with ProcessPoolExecutor(jobs) as pool:
        for v, y, b, c in pool.map(check_one, tasks, chunksize=4):
            first = Point(v)
            if not (last_y < first.y() and last_b < first.bt()):
                raise AssertionError(("组间严格性", v))
            last_y, last_b = y, b
            count += c
    return dict(count)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--degree", type=int, default=4)
    p.add_argument("--length", type=int, default=3)
    p.add_argument("--through", type=int, default=3)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--generic", action="store_true")
    print(run(**vars(p.parse_args())))
