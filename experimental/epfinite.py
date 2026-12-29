"""再向旧源取一笔独立次数。target、cap、rep 返回次数表。"""

from experimental import multik as mk
from experimental.m_open import bare, bt, bt_standard
from full import weak_y as wy
from full.normal_y import normalize
from low.native_bt import bt_step, reachable


def grade(d, j):
    if j is None:
        j = d
    if type(d) != int or type(j) != int or not 0 <= j <= d:
        raise ValueError("需要整数 d ≥ j ≥ 0")
    return j


def raw(d, j=None):
    return (1,) + mk.point(d, 2)[4:] + (grade(d, j) + 5,)


def D(x, p, d, count, j=None):
    return d, (((x, bare),) + ((p, (grade(d, j), ())),) * count,)


def target(d, j=None):
    return ((), ((0, (d, (((1, bare), (0, (grade(d, j), (((2, bare),),)))),))),))


def cap(d, l, j=None):
    j = grade(d, j)
    J = d, (D(3, 1, d, l - 1, j)[1][0], ((4, D(5, 4, d, l, j)),))
    return (
        (),
        ((0, D(1, 0, d, l, j)),),
        ((1, D(2, 1, d, l, j)),),
        ((2, D(3, 1, d, l, j)), (2, J)),
        ((1, (j, (((4, bare),),))), (1, bare)),
    )


def rep(d, n, j=None):
    return bt.step(cap(d, n + 4, j), n)


def check(dmax=3, nmax=4):
    ncase = 0
    for d in range(dmax + 1):
        for j in range(d + 1):
            x = raw(d, j)
            y = mk.point(d, 2) + (j + 5,)
            assert wy.standard(y) and normalize(x) == y
            b = target(d, j)
            assert bt_standard(bt.decode(b))
            for n in range(nmax + 1):
                C = cap(d, n + 4, j)
                assert bt_standard(bt.decode(C)), (d, j, n, "cap")
                B = bt_step(bt.decode(b), n + 5)
                assert B > bt.decode(C) and reachable(B, bt.decode(C))
                assert bt.decode(rep(d, n, j)) == bt_step(bt.decode(C), n)
                ncase += 1
    return ncase


if __name__ == "__main__":
    print(check())
