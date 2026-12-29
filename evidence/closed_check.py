"""以静态表产生候选，原生 BT 复验，再查闭高读写、两次归约及严格次序。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice

from experimental import closed_forests as cf
from experimental import mixed_parents as mp
from full import palette
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from full.weak_y import standard
from low.native_bt import show_bt


def prices(group):
    z = cf.Z
    a = (0, cf.I)
    b = (1, ())
    c = (1, cf.I)
    d = (2, ())
    e = (2, cf.I)
    t = ((), ())
    u = ((), ((0, ()),))
    v = u + ((),)

    def wrap(k):
        return ((), ((0, cf.height(1, k)),))

    return {
        "basic": [z, a, b],
        "four": [z, a, b, c],
        "six": [z, a, b, c, d, e],
        "mixed": [z, a, (0, t), b, c, (1, t)],
        "body": [z, (0, t), (0, u), (0, v), (0, u + (((1, ()),),))],
        "recursive": [z, (0, wrap(a)), b, (1, wrap(a)), (1, wrap(b)), (1, wrap(c))],
        "tall": [z, a, (0, wrap((0, wrap(a)))), (1, wrap((1, wrap(b)))), (2, wrap(d))],
    }[group]


def slots(p, n, d):
    for j in range(p + 1):
        for k in range(d):
            e = (j, k)
            yield (e,)
            if n > 1:
                for z in slots(j, n - 1, d):
                    if e >= z[0]:
                        yield (e,) + z


def _cases(n, limit, total, keys, extra):
    def go(g, b, rem, seen):
        if not rem or len(g) > n:
            return
        x = len(g)
        for c in slots(x - 1, min(rem, limit), len(keys)):
            table = g + (c,)
            if not palette.standard(table):
                continue
            new = b + (tuple((p, cf.height(x, keys[k])) for p, k in c),)
            now = seen or any(
                keys[k][0] and not keys[k][1] or keys[k][1] not in ((), cf.I)
                for _, k in c
            )
            if now or not extra:
                yield new
            yield from go(table, new, rem - len(c), now)

    yield from go(((),), ((),), total, False)


def _check(item):
    bset, also = item
    out = []
    counts = Counter()
    for b in bset:
        if not bt_standard(b):
            counts["filtered"] += 1
            continue
        u = cf.raw(b)
        y = normalize(u)
        if not standard(y):
            raise AssertionError(("非标准", show_bt(b), y))
        f = cf._canonical(cf.read_raw(thin(y)))
        if b != f:
            raise AssertionError(("正规词回读", show_bt(b), show_bt(f), u, y))
        codes = [h for c in cf.prices(b) for p, h in c]
        if also:
            if cf._canonical(cf.read_raw(u)) != b:
                raise AssertionError(("原词回读", show_bt(b), u))
            if all(h == cf.Z or h[1] == cf.I for h in codes):
                if mp.raw(b) != u:
                    raise AssertionError(("换父程序", show_bt(b)))
                counts["same_as_J"] += 1
        counts["ok"] += 1
        if any(len({p for p, h in c}) > 1 for c in b):
            counts["split_parents"] += 1
        if any(h[1] not in ((), cf.I) for h in codes):
            counts["inside"] += 1
        if any(h[0] and not h[1] for h in codes):
            counts["full"] += 1
        out.append((b, y))
    return counts, out


def run(length=3, slots=2, total=4, group="mixed", jobs=1, also=False, extra=False):
    if min(length, slots, total, jobs) < 1:
        raise ValueError("参数应为正整数")
    keys = prices(group)
    if sorted(set(keys)) != keys:
        raise ValueError("价格表未排序")
    stream = _cases(length, slots, total, keys, extra)

    def batches():
        while v := tuple(islice(stream, 48)):
            yield v, also

    result = Counter()
    a = z = ()
    with ProcessPoolExecutor(jobs) as pool:
        for cnt, out in pool.map(_check, batches()):
            result += cnt
            for b, y in out:
                if a >= b or z >= y:
                    raise AssertionError(("顺序", show_bt(a), z, show_bt(b), y))
                a, z = b, y
    return dict(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--length", type=int, default=3)
    p.add_argument("--slots", type=int, default=2)
    p.add_argument("--total", type=int, default=4)
    p.add_argument(
        "--group",
        choices=("basic", "four", "six", "mixed", "body", "recursive", "tall"),
        default="mixed",
    )
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument(
        "--also", action="store_true", help="复查未归约原词，纯 J 子族与换父版本再比对"
    )
    p.add_argument("--extra", action="store_true", help="跳过每个高度均为 J 或裸的项")
    print(run(**vars(p.parse_args())))
