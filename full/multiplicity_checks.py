"""对多次回款读法作确定性压力测试，不借用另一个候选算法。"""
from __future__ import annotations

from itertools import product
from . import multiplicity as bridge
from . import weak_y as wy
from .embedding import bt_standard
from low.native_bt import bt_step, show_bt


def slot(x):
    return x, ()


def unit(start, count, kind):
    """在同一根上添一个实单元。kind 枚举末树的十种边界。"""
    x = len(start)
    word = start + ((slot(0),)*3,) + ((slot(x),slot(0),slot(0)),)*count
    if kind == 0:
        return word
    if kind == 1:
        return word + ((slot(x),),)
    y = len(word)
    word += ((slot(x),slot(0)),)
    if kind == 2:
        return word
    if kind == 3:
        return word + ((slot(y),),)
    if kind == 4:
        return word + ((slot(y),slot(0)),)
    if kind in (5,6,9):
        k = y if kind != 6 else 0
        name = ((slot(y+1),slot(k)),)
        word += (((y,name),),)
        return word + ((slot(y),)*3,) if kind == 9 else word
    if kind in (7,8):
        return word + ((slot(y),)*(kind-5),)
    raise ValueError(kind)


def terms(reader=bridge):
    p = reader.BT_TOP[:2]
    seen = set()
    for a,b,c in product(range(10), repeat=3):
        first = unit(p,1,a)
        seen.add(unit(first,0,b))
        seen.add(unit(unit(first,0,b),0,c))
        seen.add(unit(unit(first,1,b),0,c))
    # 同时越过一位和多位，覆盖首次改名的极限。
    for d in range(2,8):
        for e in range(d):
            for a,b in product((0,2,5),repeat=2):
                seen.add(unit(unit(p,d,a),e,b))
    return sorted(x for x in seen if x < reader.BT_TOP and bt_standard(x))


def verify(reader=bridge):
    for n in range(10):
        x = bt_step(reader.BT_TOP,n)
        y = wy.step(reader.Y_TOP,n)
        if reader.to_BT(y,fast=False) != x or reader.from_BT(x) != y:
            raise AssertionError(("首支",n))
    earlier = []
    for module in ("secondary","tower","triple_tail","triple_weak","triple_mixed",
                   "boundaries","orbit","digits","wood","wild","layers","caps",
                   "ringcap","double"):
        from importlib import import_module
        sub = import_module("."+module,__package__)
        earlier.append((sub.BT_TOP,sub.Y_TOP))
    for x,y in earlier:
        if reader.to_BT(y,fast=False) != x or reader.from_BT(x) != y:
            raise AssertionError(("早期端点",y,show_bt(x)))
    tests = terms(reader)
    last_y = last_key = ()
    for x in tests:
        key = reader._bt_key(x)
        if not last_key < key:
            raise AssertionError(("相同或反序的读数",show_bt(x)))
        if not reader._bt_key(bt_step(x,1)) < key:
            raise AssertionError(("分支不降",show_bt(x)))
        y = reader.from_BT(x)
        if not (last_y < y and wy.standard(y) and reader.y_key(y)==key):
            raise AssertionError(("反查",show_bt(x),y))
        if reader.to_BT(y,fast=False) != x:
            raise AssertionError(("回代",show_bt(x),y))
        last_y, last_key = y,key
    print(f"前十支、{len(earlier)} 个较早端点和 {len(tests)} 个不同标准样本均通过")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-grade", action="store_true", help="改测可数级别的读法")
    args = parser.parse_args()
    if args.limit_grade:
        from . import limit_grade
        verify(limit_grade)
    else:
        verify()
