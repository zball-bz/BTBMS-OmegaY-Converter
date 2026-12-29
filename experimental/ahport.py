"""核对同一标点下的多次最低行试验。"""

from __future__ import annotations

from collections import Counter

from . import aheads as a
from . import multik as m
from .ledge_v_port import _run
from .multiport import cap, table, zero


def trial(d, k):
    root = a.raw(d, ((k, ()),), tail=())
    y = _run(root, 1)
    frame = 2 * k + 3
    late = 2 + frame
    y = _run(y[: late + 4], 4)
    p, q, g = 2, 3, 4
    cups = [(5 + 2 * i, 6 + 2 * i) for i in range(k)]
    # 首批右哨后保留高点即可。
    bank = [late + 1 + 2 * j for j in range(1, 5)]
    y = y[: bank[-1] + 1]

    def shift(c, via):
        nonlocal y, p, q, g, cups, bank
        gap = len(y) - 1 - c
        y = cap(y, c, m.Q(p, d + 1), 1, via)
        p += gap if p >= c else 0
        q += gap
        g += gap
        cups = [(u + gap, t + gap) for u, t in cups]
        bank = [i + gap for i in bank[:-1]]
        y = y[: bank[-1] + 1]

    old = p
    early = q
    shift(q, g)
    shift(p, q)
    addr = m.price(old, early, d, d)
    ready = m.Q(1)
    use = m.price(p, q, d, 1)
    keep = m.price(p, q, d, 0)
    lengths = []

    def check():
        T = table(y)
        assert T[-1][q] >= keep and T[-1][g] >= zero
        assert T[-1][early] >= addr
        for u, t in cups:
            assert T[u][q] >= use and T[u][g] >= zero
            assert T[t][p] >= ready and T[t][g] >= zero and T[t][u] >= zero

    check()
    while cups:
        gap = len(y) - 1 - g
        y = cap(y, g, zero, 1)
        g += gap
        cups = [(u + gap, t + gap) for u, t in cups]
        u, t = cups.pop()
        y = y[: t + 1]
        # 在第二缝验证两处最低行及早价，随后走截尾拒绝分支。
        middle = 2 * t - p
        y = cap(y, p, ready, 2)[: middle + 1]
        T = table(y)
        assert all(T[i][:p] == T[p] and T[i][g] and T[i][u] for i in (t, middle))
        y = y[: t + 1]
        y = cap(y, u, zero, 1)[: t + 1]
        assert table(y)[t][q] >= use
        y = cap(y, q, use, 2)[: 2 * t - q + 1]
        T = table(y)
        assert T[-1][t] >= m.price(p, t, d, 0)
        check()
        lengths.append(len(y))
    return lengths


def audit():
    out = Counter()
    for d in (0, 1):
        for k in (1, 2, 3):
            v = trial(d, k)
            out["width"] = max(out["width"], max(v))
            out["calls"] += len(v)
    return out


if __name__ == "__main__":
    print(audit())
