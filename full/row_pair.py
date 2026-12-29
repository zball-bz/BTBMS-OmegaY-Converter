"""一个同根高行族的有限双向公式。子序保序，未把全秩相同作为已证。"""
from __future__ import annotations

from low.native_bt import parse_bt

B = parse_bt("(0)(1^(2,1))")
Y2 = (1, 3, 4, 2, 5, 8, 10, 4)


def y_prefix(k):
    y = list(Y2)
    for j in range(2, k):
        y.extend(((1 << (j+1))+1, 3*(1 << j)+2, 7*(1 << (j-1))+3, 1 << (j+1)))
    return tuple(y)


def raw(parent, n):
    return ((parent, ()),)*n


def validate(k, r, t, h):
    if not (3 <= k and 1 <= r < t <= k and -1 <= h <= k):
        raise ValueError("不在高行双父族内")


def bt(k, r, t, h=0):
    validate(k, r, t, h)
    tail = (raw(3, 1),) if h == -1 else (raw(0, h),) if h else ()
    return B + (raw(0, k), raw(2, r)+raw(0, t-r)) + tail


def y(k, r, t, h=0):
    validate(k, r, t, h)
    s = k if h == -1 else max(t, h)
    z = 1+(1 << (k+1))-(1 << (k-r))-(1 << (k+1-t))+(1 << (s-t))
    tail = (z+1,) if h == -1 else (1 << h,) if h else ()
    return y_prefix(k)+(z,)+tail


def from_BT(b):
    if len(b) not in (4,5):
        raise ValueError("只读四列或五列")
    k = len(b[2])
    t = len(b[3])
    r = sum(parent == 2 for parent, _ in b[3])
    h = 0 if len(b) == 4 else -1 if b[4] == raw(3, 1) else len(b[4])
    if bt(k, r, t, h) != b:
        raise ValueError("不合本族的父槽形式")
    return y(k, r, t, h)


def to_BT(word):
    word = tuple(word)
    k, n = divmod(len(word),4)
    if k < 3 or n not in (1,2) or word[:4*k] != y_prefix(k):
        raise ValueError("不合本族前缀")
    z = word[4*k]
    if type(z) is not int or not (1 << k) < z < (1 << (k+1)):
        raise ValueError("首个后接数越界")
    d = (1 << (k+1))-z
    a = d.bit_length()-1
    r = k-a
    t = k+1-(1+d-(1 << a)).bit_length()
    if n == 1:
        h = 0
    elif word[-1] == z+1:
        h = -1
    elif type(word[-1]) is int and 1 < word[-1] <= (1 << k):
        h = word[-1].bit_length()-1
    else:
        raise ValueError("第二后接数越界")
    if word != y(k, r, t, h):
        raise ValueError("本族公式重新计算后不匹配")
    return bt(k, r, t, h)


def verify(last=9):
    from . import weak_y as wy, row_tower as general
    from .embedding import bt_standard
    count = 0
    prev_b = prev_y = ()
    for k in range(3, last+1):
        for r in range(1, k):
            for t in range(r+1, k+1):
                for h in (*range(k+1), -1):
                    a, w = bt(k,r,t,h), y(k,r,t,h)
                    if not (prev_b < a and prev_y < w):
                        raise AssertionError(("次序", k, r, t, h))
                    if not (bt_standard(a) and wy.standard(w) and to_BT(w)==a and from_BT(a)==w):
                        raise AssertionError(("标准性或回代", k, r, t, h))
                    if general._bt_key(a) != general.y_key(w):
                        raise AssertionError(("完整读数", k, r, t, h))
                    count += 1
                    prev_b, prev_y = a, w
    print(f"{count} 组显式公式均通过标准性、内部次序、回代和候选读数比较")


if __name__ == "__main__":
    verify()
