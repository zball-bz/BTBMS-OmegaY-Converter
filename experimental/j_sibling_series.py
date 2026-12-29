"""等高早名同胞的整族下支。给定主干和旧名，只需核对有限个首项。"""

from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import j_mixed_names as names
from . import j_name_path as main
from . import j_name_return as back
from .reverse_open import _need


@lru_cache(maxsize=256)
def _data(x, q):
    _need(type(x) is int and type(q) is int and x >= 2 and 0 <= q < x, "参数越界")
    root = names._make(main._chain(x), (1,), q)
    top = root + (((x, ()),),)
    y = back.invert(top)
    one = bt_step(top, 1)
    z = back.invert(one)
    _need(wy.standard(y) and wy.standard(z), "两个入口须为标准词")
    if q == x - 1:
        _need(z == wy.step(y, 1), "首个同胞未对齐")
        return top, y, (), (), ()
    prefix = y[:-2]
    word = y[-2:-1]
    d = word[0]
    _need(y[-1] == d + 1 and wy.cut(y)[-1] == len(y) - 2, "末尾不是宽一的裸孩子")
    k = 1 + int(q > 0)
    suffix = z[len(prefix) + k :]
    _need(
        z == prefix + word * k + suffix and suffix and max(suffix) < d,
        "收尾未落在较低区间",
    )
    for m in range(k, len(suffix) + 1):
        _need(wy.standard(prefix + word * m + suffix), "有限初段内存在不标准的收尾")
    return top, y, prefix, word, suffix


def pair(x, q, n):
    """返回 B[n] 与它的标准 Y 候选。B 是纯干末端 K_q 再接一裸。"""
    _need(type(n) is int and n >= 0, "编号须为非负整数")
    top, y, prefix, word, suffix = _data(x, q)
    t = bt_step(top, n)
    if not n:
        v = back.invert(t)
    elif not word:
        v = wy.step(y, n)
    else:
        v = prefix + word * (n + int(q > 0)) + suffix
    _need(bt_standard(t) and wy.standard(v), "未通过原生标准性")
    return t, v


def invert(t):
    t = tuple(t)
    _need(len(t) > 2 and bt_standard(t), "需要一段标准的早名同胞")
    x = next(
        (i for i, c in enumerate(t[1:], 1) if c != ((i - 1, main.price(2, i)),)), None
    )
    _need(x is not None and t[x] and t[x][0][1] and len(t[x][0][1][0]) == 2, "没有早名")
    q = t[x][0][1][0][1][0]
    u, y = pair(x, q, len(t) - 1 - x)
    _need(t == u, "列号或早名不匹配")
    return y


def predict(y):
    y = tuple(y)
    _need(len(y) > 5 and wy.standard(y), "需要带有早名同胞的标准 Y")
    i = y.index(2, 1)
    x = y.index(5, i + 1) - i - 2
    for q in range(x):
        try:
            top, z, prefix, word, suffix = _data(x, q)
            if word:
                n = len(y) - len(prefix) - len(suffix) - int(q > 0)
            else:
                width = len(z) - 1 - wy.cut(z)[-1]
                n = (len(y) - len(z) + 1) // width
            for j in dict.fromkeys((0, n)):
                if j < 0:
                    continue
                t, v = pair(x, q, j)
                if y == v:
                    return t
        except (ValueError, IndexError, KeyError, ArithmeticError):
            continue
    raise ValueError("不属于所选的同胞族")
