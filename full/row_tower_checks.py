"""同根高行在原生路径上的双向有限检验。"""
from __future__ import annotations

from collections import Counter
from multiprocessing import Pool

from . import row_tower as reader, weak_y as wy
from low.native_bt import bt_step, show_bt


def children(p, cap):
    for k in range(1, cap+1):
        y = p+(k,)
        if not wy.standard(y):
            break
        yield y


def check_group(args):
    k, p, take = args
    y0 = p
    a0 = reader.y_key(y0)
    prev = a0
    count = inv = 0
    for j,y in enumerate((p,*children(p,72))):
        a = reader.y_key(y)
        if j and a <= prev:
            raise AssertionError(("次序", k, y))
        if j == take:
            b = reader.to_BT(y, fast=False)
            if reader._bt_key(b) != a or reader.from_BT(b) != y:
                raise AssertionError(("双向定位", k, y, show_bt(b)))
            inv += 1
        prev = a
        count += 1
    return k, p, a0, prev, count, inv


def verify():
    reader.replay()
    tasks = []
    for k in range(3,9):
        p = wy.step(reader.Y_TOP, k-2)[:-3]
        b = bt_step(reader.BT_TOP, k-1)
        if reader.to_BT(p, fast=False) != b or reader.from_BT(b) != p:
            raise AssertionError(("行数", k))
        for j, word in enumerate(children(p,105)):
            tasks.append((k,word, (17*j+11)%73 if k<=6 or j%3==0 else -1))
    result = Counter()
    prev = ()
    with Pool(4) as pool:
        for k,p,first,last,n,m in pool.imap(check_group,tasks):
            if first <= prev:
                raise AssertionError(("组间次序",k,p))
            prev = last
            result[k] += n
            result["双向"] += m
    print(dict(result))
    print(f"独立核对 {sum(result[k] for k in range(3,9))} 项的严格次序")


if __name__ == "__main__":
    verify()
