"""把一棵薄森林的根换成两位，在真实位置取有限脚本并重启。"""

from collections import Counter

from experimental import deep_heads as dh
from experimental import multik as m
from experimental.ledge_v_port import _run
from experimental.multiport import cap, table, zero
from full import weak_y as w
from full.ordinal_y import components, is_thin


def cut_label(y, g, T):
    """检查完整标签，返回下一个位置。"""
    i = g + 1
    for u in components(T):
        a = y[i]
        assert y[i + 1] > a
        n = len(u) - 1
        assert y[i + 2 : i + 2 + n] == tuple(k + a - 1 for k in u[1:])
        i += 2 + n
    return i


def reduce(y, g, T, script):
    y = y[: cut_label(y, g, T)]
    for n in script:
        label = w.step(T, n, check=False)
        y = y[:-2] if T[-1] == 1 else _run(y, n) if n else y[:-1]
        assert cut_label(y, g, label) == len(y)
        T = label
    return y, T


def choose(t, n):
    """生成一份到达 U 及额外末根的脚本。"""
    assert is_thin(t) and t
    script = []
    if t[-1] != 1:
        t = w.step(t, n, check=False)
        script.append(n)
    while t[-1] != 1:
        script.append(0)
        t = t[:-1]
    return tuple(script), t[:-1]


def trial(d, T, n=2):
    base = dh.base_y(d)
    root = base[:-2] + dh.packet(T, base[-2]) + (base[-2] - 1,)
    y = _run(root, 1)
    late = len(root) - 1
    y = _run(y[: late + 4], 5)
    p, q, g = 2, 3, 4
    bank = [late + 1 + 2 * j for j in range(1, 6)]
    y = y[: bank[-1] + 1]

    def shift(c, via):
        nonlocal p, q, g, y, bank
        gap = len(y) - 1 - c
        y = cap(y, c, m.Q(p, d + 1), 1, via)
        p += gap if p >= c else 0
        q += gap
        g += gap
        bank = [i + gap for i in bank[:-1]]
        y = y[: bank[-1] + 1]
        cut_label(y, g, T)

    early = q
    old = p
    shift(q, g)
    shift(p, q)
    addr = m.price(old, early, d, d)
    use = m.price(p, q, d, 1)
    keep = m.price(p, q, d, 0)
    ready = m.Q(1)

    def verify():
        f = table(y)
        assert f[-1][q] >= keep and f[-1][g] >= zero and f[-1][early] >= addr
        i = g + 1
        for u in components(T):
            assert f[i][q] >= use and f[i][g] >= zero
            assert f[i + 1][p] >= ready and f[i + 1][g] >= zero and f[i + 1][i] >= zero
            i += len(u) + 1
        assert cut_label(y, g, T) == i

    verify()
    count = Counter()
    while T:
        gap = len(y) - 1 - g
        y = cap(y, g, zero, 1)
        g += gap
        script, U = choose(T, n)
        y, K = reduce(y, g, T, script)
        assert K == U + (1,)
        u = len(y) - 2
        t = u + 1
        middle = 2 * t - p
        y = cap(y, p, ready, 2)[: middle + 1]
        f = table(y)
        assert all(f[i][:p] == f[p] and f[i][g] and f[i][u] for i in (t, middle))
        y = cap(y[: t + 1], u, zero, 1)[: t + 1]
        assert table(y)[t][q] >= use
        y = cap(y, q, use, 3)[: 3 * t - 2 * q + 1]
        f = table(y)
        assert f[-1][t] >= m.price(p, t, d, 0)
        T = U
        verify()
        n = 0
        count["restarts"] += 1
        count["steps"] += len(script)
        count["peak"] = max(count["peak"], len(y))
    return count


def check():
    score = Counter()
    for d in range(3):
        for t in [
            (1, 2),
            (1, 2, 2),
            (1, 2, 4),
            (1, 2, 5, 8),
            (1, 2, 4, 1, 2),
            (1, 2, 3, 1),
            (1, 2, 3, 1, 2, 3, 1, 2),
        ]:
            for n in range(3):
                r = trial(d, t, n)
                score["trials"] += 1
                score["peak"] = max(score["peak"], r.pop("peak"))
                score.update(r)
    return score


if __name__ == "__main__":
    print(check())
