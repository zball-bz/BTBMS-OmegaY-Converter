"""反方向的全部支号。直接写出 T*_λ[m] 对应的标准 Y，不生成 BT 大表。

数学推导见 graded_bell_zero.md。层数 d 为任意正整数。b=首次数−1。
"""

from __future__ import annotations

from itertools import accumulate, combinations_with_replacement
from math import comb

from full import weak_y as wy
from full.chain_mass import direct
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import graded_bell as bell
from . import graded_letters as g


def repeat_weight(b):
    if b < 1:
        raise ValueError("重用正次时需有 b ≥ 1")
    return sum(c * comb(b, k) for k, c in enumerate((11, 22, 45, 62, 52, 23, 4)))


def last_zero(ns):
    """BT 第 0 支反读所得相对 4 头。"""
    ns = bell.indices(ns)
    _, _, h = bell.y_data(ns)
    a = ns[0]
    d = len(ns)
    if a == 1:
        # 末价为 0，旧号第二裸改根。d≥2 时同样的前段再用一次。
        body = h[:-2]
        if d == 1:
            return body + (h[-2] - 2,)
        return body + (h[-2] - 1,) + body[1:] + (h[-2] - 2,)
    b = a - 1
    # 这串只用于算质量。前两个次数 b,a 是严格增加的。
    ext = (b,) + ns
    u = tuple(accumulate(direct(ext)[1:], initial=2))
    x = tuple(accumulate(u[1:], initial=4))
    z = x[-1] + u[-1] + 1
    t = z + u[-1] + 2
    out = h[:-1] + x[1:] + (z, t, t + u[-1] - ns[-1])
    for j in range(d + 1, 2, -1):
        r = x[j] + u[j] - ext[j - 1] + 1
        out += (x[j], r, r + u[j - 1] - ext[j - 2])
    w = out[-1] - 1
    c = repeat_weight(b)
    v = w + c
    m = v + c - 3 * (b - 1)
    return out[:-1] + (w, v, m, m + u[2] - a)


def y_branch(ns, m=0, *, bt=True):
    """bt=True 使用 BT 母项的支号，否则取 Y 母项相同号的原生支。"""
    ns = bell.indices(ns)
    if type(m) is not int or m < 0:
        raise ValueError("支号应为非负整数")
    p, s, h = bell.y_data(ns)
    r = h[1] + 5
    stride = r - 1
    v = s[1:] + h + (r,)
    end = s[1:] + last_zero(ns) if bt else v
    return (
        p
        + tuple(i * stride + x for i in range(m) for x in v)
        + tuple(m * stride + x for x in end)
    )


def bt_branch(ns, m=0, *, bt=True):
    """独立按高度末槽重挂，不调用原生取支。"""
    if type(m) is not int or m < 0:
        raise ValueError("支号应为非负整数")
    ns = bell.indices(ns)
    b = () if bt else ((), ())
    for _ in range(m + 1):
        b = tuple(bell.blocks(ns, b))
    return b


def check(ns, count=3, full=True):
    ns = bell.indices(ns)
    y, b = bell.pair(ns, "*", "*")
    prev_y = ()
    for m in range(count):
        u, v = (y_branch(ns, m, bt=i) for i in (True, False))
        c, d = (bt_branch(ns, m, bt=i) for i in (True, False))
        assert v == wy.step(y, m)
        assert c == bt_step(b, m)
        assert prev_y < u < v < y
        assert c < d < bt_step(b, m + 1) < b
        assert wy.standard(u) and bt_standard(d)
        if full:
            assert g.invert(c) == u and g.predict(u) == c
            assert g.invert(d) == v and g.predict(v) == d
        prev_y = v
    return count


def audit(degrees=3, depth=4, branches=3, full=1):
    n = 0
    for k in range(1, depth + 1):
        for rev in combinations_with_replacement(range(1, degrees + 1), k):
            ns = rev[::-1]
            try:
                n += check(ns, branches, full)
            except Exception:
                print("ERROR", ns, flush=True)
                raise
        print(k, n, flush=True)
    return n


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["audit"]:
        audit(*map(int, sys.argv[2:]))
    else:
        ns = tuple(map(int, sys.argv[2:])) or (1, 1)
        print(*y_branch(ns, int(sys.argv[1]) if sys.argv[1:] else 0), sep=",")
