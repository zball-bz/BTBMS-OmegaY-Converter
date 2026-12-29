"""检验级别内部再用本名的候选，固定取样范围。"""
from . import nested_grade as candidate
from . import weak_y as wy
from low.native_bt import bt_step, show_bt


def children(prefix):
    for d in range(1,60):
        word = prefix+(d,)
        if not wy.standard(word):
            break
        yield word


def verify():
    count = checked = 0
    low = candidate.Y_TOP[:-1]+(15,)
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
