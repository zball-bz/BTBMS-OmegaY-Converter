"""对四个相邻上界运行固定深度的候选读数检查。"""
from __future__ import annotations

from argparse import ArgumentParser
from importlib import import_module
from multiprocessing import Pool

from low.native_bt import show_bt
from . import weak_y as wy

FAMILIES = ("outer_grade", "nested_grade", "return_tree", "third_shelf")


def children(prefix):
    for k in range(1, 80):
        y = prefix + (k,)
        if not wy.standard(y):
            break
        yield y


def check_prefix(task):
    name, prefix = task
    module = import_module("." + name, __package__)
    last_word = prefix
    previous = module.y_key(prefix)
    count = inversions = 0
    for second in children(prefix):
        for third in children(second):
            for word in children(third):
                key = module.y_key(word)
                if key <= previous:
                    raise AssertionError((name, "组内次序", word))
                if count % 271 == 0:
                    b = module.to_BT(word, fast=False)
                    if module._bt_key(b) != key or module.from_BT(b) != word:
                        raise AssertionError((name, "双向回代", word, show_bt(b)))
                    inversions += 1
                count += 1
                previous = key
                last_word = word
    return name, prefix, last_word, previous, count, inversions


def verify(workers):
    total = samples = 0
    with Pool(workers) as pool:
        for name in FAMILIES:
            module = import_module("." + name, __package__)
            upper = module.Y_TOP
            bound = upper[:-1] + (upper[-1] - 1,)
            last = module.y_key(bound)
            number = inversions = 0
            tasks = [(name, p) for p in children(bound)]
            for _, prefix, last_word, previous, n, m in pool.imap(check_prefix, tasks):
                if module.y_key(prefix) <= last:
                    raise AssertionError((name, "组间次序", prefix))
                last = previous
                number += n
                inversions += m
            # 上端是调用者给定的界标，严格下段的 y_key 不含此项。
            cover = next(w for n in range(1, 12)
                         if (w := wy.step(upper, n)) > last_word)
            if module.y_key(cover) <= last or module.to_BT(cover, fast=False) >= module.BT_TOP:
                raise AssertionError((name, "真支越界", cover))
            print(f"{name}   次序 {number}  双向回代 {inversions}", flush=True)
            total += number
            samples += inversions
    print(f"合计   次序 {total}  双向回代 {samples}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=3)
    verify(parser.parse_args().workers)
