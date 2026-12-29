"""相对标准强词与真正 ε 数标准词的直接互译。见 strong_crown.md。"""

from full import ordinal_y as oy
from full import strong as st
from full import weak_y as wy

L = wy.extend((), 0, 0)
B = wy.extend((), 1, 0)


def project(t, *, check=True):
    """给出高首段 P、切口下标以及是否单独使用 P。"""
    t = tuple(t)
    if check and not st.standard(t):
        raise ValueError("需要相对标准强词")
    if t == st.BASE:
        return t, len(t), True
    A = wy.encode(t, check=False)
    table = [()]
    for j, c in enumerate(A[2:], 2):
        if t[j] == 4:
            return wy.decode(tuple(table)), j, False
        p = max(i for i, h in enumerate(c) if h)
        if c[p] == L:
            v = wy.decode(tuple(table))
            return v + (v[p - 1] + 1,), j, j + 1 == len(t) and t[j] == t[p] + 1
        table.append(tuple(wy.moved(h, 1, -1) for h in c[1:]))
    return wy.decode(tuple(table)), len(t), wy.peak(A[-1]) > B


def crown(t, *, check=True):
    t = tuple(t)
    P, _, full = project(t, check=check)
    return P if full else P + t[1:]


def open_crown(y, *, check=True):
    y = tuple(y)
    if not y or check and not wy.standard(y):
        raise ValueError("需要标准 ε 数")
    t = (1,) + y[y.index(2) :] if 2 in y else oy.thin(y)
    if check and (not st.standard(t) or crown(t, check=False) != y):
        raise ValueError("不是 ε 数或约定的底")
    return t
