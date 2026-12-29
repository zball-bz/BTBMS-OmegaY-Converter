"""检验最后的 y 树与 x 树在第一零项前后的交接。"""
from __future__ import annotations

from itertools import product
from multiprocessing import Pool

from low.native_bt import bt_step, show_bt

from . import nested_grade as reader, weak_y as wy
from .embedding import bt_standard
from .multiplicity_checks import slot, unit


def tree(t, p, variant):
    # 与多级试验用同一组十种形状，底父改为上一枚 x 或 y。
    if variant == 0:
        return t
    if variant == 1:
        return t + ((slot(p),),)
    y = len(t)
    t += ((slot(p), slot(0)),)
    if variant == 2:
        return t
    if variant == 3:
        return t + ((slot(y),),)
    if variant == 4:
        return t + ((slot(y), slot(0)),)
    if variant in (5, 6, 9):
        k = 0 if variant == 6 else y
        name = ((slot(y+1), slot(k)),)
        t += (((y, name),),)
        return t + ((slot(y),)*3,) if variant == 9 else t
    if variant in (7, 8):
        return t + ((slot(y),)*(variant-5),)
    raise ValueError(variant)


def piece(t, ys, tail):
    x = len(t)
    t += ((slot(0),)*3,)
    for v in ys:
        y = len(t)
        t += ((slot(x), slot(0), slot(0)),)
        t = tree(t, y, v)
    return tree(t, x, tail)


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


def terms():
    base = reader.BT_TOP[:2]
    for y, x in product(range(10), repeat=2):
        for first in ((y,), (y, 0), (y, y)):
            t = piece(base, first, x)
            yield t
            for q in (0, 1, 2, 4, 5, 6):
                yield unit(t, 0, q)
                yield unit(unit(t, 0, q), 0, 0)
            for k in (0, 1, 2, 4, y):
                yield piece(t, (k,), 0)
                yield unit(piece(t, (k,), 0), 0, 0)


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
