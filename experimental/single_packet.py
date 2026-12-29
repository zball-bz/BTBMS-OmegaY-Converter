"""一裸四点组的末次试验及重建右哨。"""

from full import weak_y as w
from full.normal_y import normalize

from .m_packets import cap
from .m_packets import zero as ell
from .single_bare import candidate


def point(d):
    if type(d) is not int or d < 0:
        raise ValueError("要求非负次数")
    return (1, d + 3, d + 4, 2, d + 5, d + 8, d + 10, 4, d + 9, d + 14, d + 17, d + 14)


def one(i, d=0):
    return w.extend((), i, d)


def exercise(d, turn=2, N=8, kind="cut"):
    raw = candidate(d)
    assert normalize(raw, shortcuts=False) == point(d)
    y = w.step(raw, N, check=False)
    s = 1
    sites = [(2 + 4 * i, 3 + 4 * i, 4 + 4 * i, 5 + 4 * i) for i in range(N + 1)]
    y = y[: sites[-1][0] + 1]

    def check():
        a = w.encode(y, check=False)
        p, g, u, t = sites[turn]
        assert a[g][p] == one(p, d + 1) and a[u][p] == one(p, 1)
        assert a[u][g] == ell
        assert a[t][u] == a[t][g] == ell and a[t][p] == one(s)
        assert a[-1][p] == one(p) and a[-1][g] == ell and not a[-1][u]
        for p0, g0, _, _ in sites[:turn]:
            assert a[-1][p0] == one(p0) and a[-1][g0] == ell

    def shift(c, h, z=None):
        nonlocal y, sites
        gap = len(y) - 1 - c
        last = sites[-2][0]
        y = cap(y, c, h, 1, z)[: last + gap + 1]
        sites = [tuple(i + gap if i >= c else i for i in a) for a in sites[:-1]]
        check()

    check()
    shift(sites[turn][1], ell)
    ctrl = sites[turn][0]
    shift(ctrl, one(ctrl, d + 1), sites[turn][1])
    p, g, u, t = sites[turn]
    # 终局恢复，先截至 t 的像，弃掉本组以后一切备用。
    gap = len(y) - 1 - g
    y = cap(y, g, ell, 1)[: t + gap + 1]
    g += gap
    u += gap
    t += gap
    first = t
    last = t + t - p
    y = cap(y, p, one(s), 2)[: last + 1]
    a = w.encode(y, check=False)
    for i in (first, last):
        assert a[i][ctrl] == one(ctrl, d) and a[i][:p] == a[p]
        assert a[i][g] == a[i][u] == ell
    if kind == "cut":
        v = y[: first + 1]
    elif kind == "last":
        v = cap(y, u, ell, 1)[: first + last - u + 1]
        u = last
    else:
        raise ValueError("未知访问")
    # 恢复 u，所有新证据的封闭见证均在新 u 前。
    x = len(v) - 1
    v = cap(v, u, ell, 1)[: x + 1]
    a = w.encode(v, check=False)
    assert a[x][p] == one(p, 1) and a[x][g] == ell
    gap = x - p
    counts = N + 2
    finish = p + counts * gap
    v = cap(v, p, one(p, 1), counts)[: finish + 1]
    a = w.encode(v, check=False)
    for k in range(1, counts + 1):
        v0 = p + k * gap
        assert a[v0][p] == one(p) and a[v0][g] == ell
        assert a[v0][ctrl] == one(ctrl, d)
        if k > 1:
            assert a[v0][x] == one(x) and a[v0][g + gap] == ell
    reserve = [p + j * gap for j in range(2, counts + 1)]
    # 以后只需普通试验和旧界的头。恢复 g+，再给旧界后添一普通点。
    newg = g + gap
    shift0 = finish - newg
    v = cap(v, newg, ell, 1)[: reserve[-2] + shift0 + 1]
    z = len(v) - 1
    newg = finish
    v = cap(v, x, one(x, d + 1), 1, newg)[: reserve[-3] + shift0 + z - x + 1]
    a = w.encode(v, check=False)
    assert a[-1][p] == one(p) and a[-1][g] == ell
    assert a[-1][x] == one(x, d) and a[-1][z] == one(z)
    return len(v)


if __name__ == "__main__":
    for d in range(4):
        print(d, [exercise(d, 1, 5, k) for k in ("cut", "last")])
