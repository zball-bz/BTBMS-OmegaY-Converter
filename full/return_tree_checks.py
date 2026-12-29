"""三行回款树相邻兄弟和不同深度的直接检查。"""
from __future__ import annotations

from itertools import product
from multiprocessing import Pool

from low.native_bt import bt_step, show_bt

from . import return_tree as reader, weak_y as wy
from .embedding import bt_standard
from .multiplicity_checks import slot, unit
from .grade_release_checks import tree


def add_tree(t, p, children, low):
    j = len(t)
    t += ((slot(p), slot(0), slot(0)),)
    for child in children:
        t = add_tree(t, j, *child)
    return tree(t, j, low)


def terms():
    base = reader.BT_TOP[:2]
    kinds = (0, 1, 2, 4, 5, 6, 9)
    for a, b, c in product(kinds, repeat=3):
        leaf = ((), a)
        pair = ((leaf,), b)
        for children in ((pair,), (((pair,), b),), (pair, leaf), (pair, pair),
                         (((leaf, leaf), b),), (((pair,), a),)):
            t = add_tree(base, 0, children, c)
            yield t
            yield unit(t, 0, 0)
            yield unit(t, 1, 0)


def trial(t):
    if not bt_standard(t):
        return None
    value = reader._bt_key(t)
    for n in (0, 1, 2):
        child = bt_step(t, n)
        if reader._bt_key(child) >= value:
            raise AssertionError(("真支不降", n, show_bt(t)))
    s = reader.from_BT(t)
    if not wy.standard(s) or reader.y_key(s) != value or reader.to_BT(s, fast=False) != t:
        raise AssertionError(("真支查找", show_bt(t), s))
    return value, s


def verify():
    tests = sorted(set(t for t in terms() if t < reader.BT_TOP))
    count = 0
    old_key = old_y = ()
    with Pool(4) as pool:
        for t, res in zip(tests, pool.imap(trial, tests, chunksize=8)):
            if res is None:
                continue
            key, word = res
            if not old_key < key or not old_y < word:
                raise AssertionError(("首差次序", show_bt(t), word, old_y))
            old_key, old_y = key, word
            count += 1
    print(f"{len(tests)} 个不同输入，其中 {count} 个标准项均通过双向回代与前三支下降")


if __name__ == "__main__":
    verify()
