"""检验三裸第二行激活的候选，固定取样范围。"""
from . import third_relative as candidate
from . import weak_y as wy
from low.native_bt import bt_step, parse_bt, show_bt
from .embedding import bt_standard


def children(prefix):
    for d in range(1,60):
        word = prefix+(d,)
        if not wy.standard(word):
            break
        yield word


def verify_missing_marker():
    cases = 0
    for n in (1, 2, 3, 5):
        b = parse_bt("(0)(1^(2,1))(1,1,1)")
        for i in range(n):
            head = len(b)
            b += (((2, ()), (2, ())),
                  ((head, (((head+1, ()), (2, ())),)),))
        if not bt_standard(b):
            raise AssertionError(("缺少标记的串", n))
        s = candidate._bt_key(b)[1][0][1][1][0][0]
        if s[2] != 0 or len(s[1][1]) != 2*(n-1):
            raise AssertionError(("第一段没有抵销", n, s))
        y = candidate.from_BT(b)
        if candidate.to_BT(y, fast=False) != b:
            raise AssertionError(("最小段", n, show_bt(b)))
        cases += 1
    for tail in ("(7,7)(8^(9,7))", "(7,7)(8^(9,7))(7,7)(10^(11,7))"):
        b = parse_bt("(0)(1^(2,1))(1,1,1)(3,3)(4^(5,3)(5,1,1)" + tail + ")")
        if not bt_standard(b):
            raise AssertionError(("内高的空起点", tail))
        for node in (b, bt_step(b,1)):
            y = candidate.from_BT(node)
            if candidate.to_BT(y, fast=False) != node:
                raise AssertionError(("内高回代", show_bt(node)))
            cases += 1
    print(f"另核对 {cases} 个无先行标记的实例与分支")


def verify():
    verify_missing_marker()
    count = checked = 0
    low = candidate.Y_TOP[:-1]+(13,)
    previous = candidate.y_key(low)
    for first in children(low):
        for second in children(first):
            for word in (second,*children(second)):
                key = candidate.y_key(word)
                if key <= previous:
                    raise AssertionError(("次序",word))
                previous = key
                if count%11 == 0:
                    b = candidate.to_BT(word,fast=False)
                    if candidate._bt_key(b)!=key or candidate.from_BT(b)!=word:
                        raise AssertionError(("两向定位",word,show_bt(b)))
                    checked += 1
                count += 1
    for j in range(10):
        y = wy.step(candidate.Y_TOP,j)
        b = bt_step(candidate.BT_TOP,j)
        if candidate.to_BT(y,fast=False)!=b or candidate.from_BT(b)!=y:
            raise AssertionError(("端点回代",j))
    print(f"检验 {count} 项的次序，{checked} 项的两向定位，及 10 组端点支")


if __name__ == "__main__":
    verify()
