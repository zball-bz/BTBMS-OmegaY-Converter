"""不用候选捷径，在三行树样本上复查按完整前缀选择开启位置的程序。"""
from __future__ import annotations

from multiprocessing import Pool

from low.native_bt import bt_step, show_bt

from . import tree_shift as reader, weak_y as wy
from .embedding import bt_standard
from .return_tree_checks import terms


def trial(t):
    if not bt_standard(t):
        return None
    value = reader._bt_key(t)
    for n in (0, 1, 2):
        if reader._bt_key(bt_step(t, n)) >= value:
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
