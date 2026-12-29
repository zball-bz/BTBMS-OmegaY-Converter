"""固定数字范围的直接有序性与双向原生路径检查。"""
from __future__ import annotations

from multiprocessing import Pool

from low.native_bt import show_bt
from . import third_open as reader
from .third_uniform_checks import children


def group(first):
    a = reader.y_key(first)
    n = m = 0
    for second in children(first):
        for y in (second, *children(second)):
            key = reader.y_key(y)
            if key <= a:
                raise AssertionError(("组内次序", y))
            a = key
            if n % 11 == 0:
                b = reader.to_BT(y, fast=False)
                if reader._bt_key(b) != key or reader.from_BT(b) != y:
                    raise AssertionError(("双向定位", y, show_bt(b)))
                m += 1
            n += 1
    return a, n, m


def verify():
    reader.replay()
    prefix = reader.Y_TOP[:-1]+(30,)
    previous = reader.y_key(prefix)
    todo = list(children(prefix))
    total = checked = 0
    with Pool(4) as pool:
        for first, (last, n, m) in zip(todo, pool.imap(group, todo)):
            if reader.y_key(first) <= previous:
                raise AssertionError(("组间次序", first))
            total += n
            checked += m
            previous = last
    print(f"核对 {total} 项的严格次序，{checked} 项的双向定位")


if __name__ == "__main__":
    verify()
