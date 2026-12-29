"""检验三裸整对激活的候选，固定取样范围。"""
from . import third_stack as candidate
from . import weak_y as wy
from low.native_bt import bt_step, parse_bt, show_bt
from .embedding import bt_standard


def children(prefix):
    for d in range(1,60):
        word = prefix+(d,)
        if not wy.standard(word):
            break
        yield word


def verify():
    # 先二行，次一列才以第三行还到旧名。
    source = parse_bt(
        "(0)(1^(2,1))(1,1,1)(3,3,1)(4,4,1)(5,5,1)(6,6)(7^(8,7))(7,7,7)(9,9,7)(10,10,7)(11,11,7)"
        "(12,12)(13^(14,13))(13,13,13)(15,15,13)(16,16,13)(17,17)(18^(19,17)(19,17))"
    )
    if not bt_standard(source) or not candidate._bt_key(bt_step(source, 1)) < candidate._bt_key(source):
        raise AssertionError("多列高度第三行前缀")
    count = checked = 0
    low = candidate.Y_TOP[:-1]+(14,)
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
