"""降次树的独立枚举、往返、无包装词的原生标准化、可选的正向交叉检查。"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice

from experimental import graded_trees as gt
from full import palette
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import show_bt


def ordered(b):
    # 直接比较深度和次数对的先序片段，独立于生成器使用的嵌套键。
    depth = [0]
    children = {}
    word = []
    for i, c in enumerate(b[1:], 1):
        p, h = c[0]
        depth.append(depth[p] + 1)
        word.append((depth[-1], len(h)))
        children.setdefault(p, []).append(i)
    for sons in children.values():
        for x, z in zip(sons, sons[1:]):
            j = z + 1
            while j < len(depth) and depth[j] > depth[z]:
                j += 1
            if word[x - 1 : z - 1] < word[z - 1 : j - 1]:
                return False
    return True


def trees(length, degree, all_trees=False,bare=False):
    def descend(b, path, left):
        if left <= 0:
            return
        for k, p in enumerate(path):
            high=len(b[p][0][1]) if p else degree
            if all_trees and len(b)>1:high=len(b[1][0][1])
            for d in range(0 if bare else 1,1+high):
                z = b + (((p, gt.price(d,len(b)) if d else ()),),)
                if (palette.standard(palette.encode(z)) if all_trees else ordered(z)):
                    yield z
                    yield from descend(z, path[: k + 1] + (len(b),), left - 1)

    yield from descend(((),), (0,), length)


def check(args):
    batch, raw_limit, branches = args
    c = Counter()
    out = []
    for b in batch:
        c["input"] += 1
        if not bt_standard(b):
            raise AssertionError(("非标准 BT", show_bt(b)))
        y = gt.invert(b, check=False)
        if not wy.standard(y):
            raise AssertionError(("非标准 Y", show_bt(b), y))
        if gt.predict(y, check=False) != b:
            raise AssertionError(("回读不等", show_bt(b), y))
        if len(b) - 1 <= raw_limit:
            word = gt.raw(b)
            if normalize(word) != y:
                raise AssertionError(("根分列正规化", show_bt(b), word, y))
            c["raw"] += 1
        if branches is not None:
            from experimental.all_degrees import predict
            from full.fan import cover

            try:
                if predict(y, check=False) != b:
                    c["other"] += 1
                else:
                    c["same"] += 1
                    prev = None
                    for n in range(branches + 1):
                        v = predict(wy.step(y, n), check=False)
                        if not v < b or prev is not None and not prev < v:
                            c["branch_order"] += 1
                            break
                        if n >= 3 and cover(b, v)[0] < n - 1:
                            c["weak_cover"] += 1
                            break
                        prev = v
                    else:
                        c["tested"] += 1
            except (
                ValueError,
                ArithmeticError,
                RuntimeError,
                KeyError,
                IndexError,
                AssertionError,
            ):
                c["undecided"] += 1
        out.append((b, y))
    return c, out


def groups(length, degree, raw_limit, branches,all_trees,bare):
    pool = trees(length, degree,all_trees,bare)
    while batch := list(islice(pool, 48)):
        yield batch, raw_limit, branches


def run(length=5, degree=3, jobs=3, raw_limit=4, branches=None,all_trees=False,bare=False):
    c = Counter()
    last_b = last_y = ()
    with ProcessPoolExecutor(jobs) as pool:
        for partial, out in pool.map(
            check, groups(length, degree, raw_limit, branches,all_trees,bare)
        ):
            c += partial
            for b, y in out:
                if not (b > last_b and y > last_y):
                    raise AssertionError(
                        ("首差方向", show_bt(last_b), show_bt(b), last_y, y)
                    )
                last_b, last_y = b, y
    return dict(c)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--length", type=int, default=5)
    parser.add_argument("--degree", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--raw-limit", type=int, default=4)
    parser.add_argument("--branches", type=int)
    parser.add_argument("--all-trees",action="store_true",help="也取路径上可回升的树")
    parser.add_argument("--bare",action="store_true",help="同时允许裸父")
    print(run(**vars(parser.parse_args())))
