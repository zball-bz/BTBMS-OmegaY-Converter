"""在一裸上方界上验证先恢复 u 再在 p 处作一次预备。"""

from full import weak_y as w
from full.normal_y import normalize

from .ledge_v_port import _lower, _run


def seed(d):
    return (1, 2, d + 5, d + 8, d + 11)


def audit(d=1, N=7):
    y = seed(d)
    assert normalize(y, shortcuts=False) == (1, d + 3, d + 4, 2, d + 5, d + 8, d + 11)
    a = _run(y, N)
    p = 4
    g = p + 1
    u = p + 2
    eps = w.extend((), 0, 0)
    Q = w.extend((), p, 0)
    U = w.extend((), p, 1)
    mark = w.extend((), p, d + 1)
    t = w.encode(a, check=False)
    assert t[u][p] == U and t[g][p] == mark
    stop = len(a) - 3
    assert all(t[stop][i] for i in (p, g, u))
    witness = stop - 6
    # 先以最晚一组的主点为活动点；储备取它以前两组主点。
    x = a[: stop + 1]
    b = _lower(x, u, stop, eps)
    y2 = _run(b, 1)[: stop + stop - u - 3 + 1]
    t2 = w.encode(y2, check=False)
    assert t2[witness] == t[witness] and witness < stop
    assert t2[stop][p] == U and t2[stop][g] == eps and not t2[stop][witness]
    assert t2[-1][stop] == eps and t2[-1][p] == Q
    # 再在移动后的 u 处取 p 对它的 U 价。
    z = _lower(y2, p, stop, U)
    x2 = len(z) - 1
    y3 = _run(z, 1)[: x2 + x2 - p - 3 + 1]
    t3 = w.encode(y3, check=False)
    assert t3[x2][p] == t3[-1][p] == Q
    assert t3[-1][x2] == w.extend((), x2, 0)
    assert t3[x2][g] == t3[-1][g] == eps
    assert t3[witness] == t[witness]
    return len(y3)


if __name__ == "__main__":
    print([audit(d) for d in range(5)])
