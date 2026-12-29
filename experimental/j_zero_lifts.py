"""高次零旧名的两重下支比较。见 j_zero_lifts.md。"""

from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import closed_forests as closed
from . import j_layered_trees as trees
from . import j_unary as unary
from .reverse_open import _need


@lru_cache(maxsize=96)
def base(d, k):
    """一个 J_(d+1) 后有 k 个同父 N_d(0)，其中 d≥2，k≥1。"""
    _need(
        type(d) is int and d >= 2 and type(k) is int and k >= 1,
        "次数须至少是 2，且同胞数为正",
    )
    t = ((), ((0, unary._price(1, d + 1, -1)),)) + tuple(
        ((1, unary._price(i, d, 0)),) for i in range(2, k + 2)
    )
    y = trees.invert(t)
    z = trees.invert(bt_step(t, 0))
    i = y.index(2, 1)
    A, R, S = y[:i], y[i:-1], z[i:]
    f = len(R) - 2
    _need(
        y[-1] == y[-2] + 2
        and R
        and R[0] == 2
        and min(R[1:]) > 2
        and z[:i] == A
        and S[0] == 2
        and min(S[1:]) > 2
        and S[:f] == R[:f]
        and S[f] + 1 == R[f],
        "末两支的实块不符合条件",
    )
    _need(
        wy.cut(y)[-1] == i
        and wy.cut(y[:-1])[-1] <= len(y) - 3
        and wy.cut(y[:-2])[-1] == i,
        "实锚不对",
    )
    W = wy.rows(y)
    _need(
        W[i] == ((wy.extend((), 0, 0), 0),)
        and W[-1][0][1] == len(y) - 2
        and len(W[-1]) == 2
        and W[-1][1][1] == i,
        "入口或末孩子不符",
    )
    return t, y, A, R, S


def pair(d, k, n):
    """求同胞表的原生第 n 支和对应的整数块候选。"""
    _need(type(n) is int and n >= 0, "只接受非负的支号")
    t, y, A, R, S = base(d, k)
    delta = R[-1] - 1
    v = (
        A
        + tuple(j + h * delta for h in range(n) for j in R)
        + tuple(j + n * delta for j in S)
    )
    b = bt_step(t, n)
    _need(bt_standard(b) and wy.standard(v), "所得项不标准")
    if n:
        _need(wy.step(y, n - 1) < v < wy.step(y, n), "相邻两支没有夹住所选实段")
    return b, v


def audit(max_degree=3, max_siblings=3, max_branch=3):
    count = 0
    for d in range(2, max_degree + 1):
        for k in range(1, max_siblings + 1):
            t, y, A, R, S = base(d, k)
            for n in range(max_branch + 1):
                b, v = pair(d, k, n)
                if n:
                    assert closed.key(len(t) - 1, b[-1][0][1]) == (
                        d - 1,
                        bt_step(t, n - 1),
                    )
                    assert wy.step(y, n) == A + tuple(
                        j + h * (R[-1] - 1) for h in range(n + 1) for j in R
                    )
                assert trees.invert(b) == v
                count += 1
    return count


if __name__ == "__main__":
    print(audit())
