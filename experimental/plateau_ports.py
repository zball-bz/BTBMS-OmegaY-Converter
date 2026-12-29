"""在每个严格新最高格移一次，并在末束上重开所需的全部早层。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import raw_steps as raw
from full import weak_y as w
from full.plateau import Plateau

from .direct_user import one


def check(z, stats, N=7, m=4):
    u = w.encode(z.y())
    x = len(u) - 1
    s = w.bad_root(u[-1])
    g = z.g
    if not 1 <= g <= z.r:
        return
    a = raw.step(u, N)
    width = x - s
    shift = 0
    if s:
        shift = s + width * (N - 1)
        a = raw.cap(a[: shift + 1], 0, one(0, z.D), 2)
    indices = tuple(i + shift + (width * 2 if i >= s else 0) for i in range(g + 1))
    p = indices[0]
    H = one(p, z.D)
    q = indices[g]
    last = shift + s + width * (N - 2)
    if s == g:
        assert a[last][: shift + s] == a[indices[g]][: shift + s]
        for h in indices[:-1]:
            assert a[last][h] == H
        assert a[last + z.tail][last] == H
        res = raw.step(a[: last + z.tail + 1], m)
        for j in range(m):
            v = last + z.tail - 1 + j
            assert res[v + 1][v] == w.extend(H, v, z.d)
        stats["tip" if z.tip else "local"] += 1
        return
    old = a[: last + 1]
    look = raw.Lookup(old)
    maximum = ()
    for i in reversed(indices[s:]):
        fee = old[last][i]
        if fee <= maximum:
            continue
        maximum = fee
        assert fee > one(0, 0) and fee < H
        target = tuple(
            min(look.floor(j, fee, True), v) for j, v in enumerate(old[last])
        )
        if i == q:
            b = old
            ID = indices
        else:
            delta = last - i
            b = raw.cap(old, i, fee, 1)
            ID = tuple(j + delta if j >= i else j for j in indices)
            assert b[last][:last] == tuple(
                min(look.floor(j, fee, True), v) if j >= i else old[i][j]
                for j, v in enumerate(old[last])
            )
            stats["first"] += 1
        t = len(b) - 1
        new = ID[g]
        h = one(ID[0], z.D)
        assert b[t][new] and b[t][new] < h
        u1 = raw.cap(b, new, b[t][new], 2)
        for j in ID[:g]:
            assert u1[t][j] == h
        z0 = t + z.tail - 1
        assert u1[z0 + 1][z0] == h
        assert all(
            u1[y][j] == h for y in range(t, z0 + 2) for j in ID[:g] + tuple(range(t, y))
        )
        hot = raw.step(u1[: z0 + 2], m)
        for j in ID[:g] + tuple(range(t, z0)):
            assert hot[-1][j] == h
        for j in range(z0, z0 + m):
            assert hot[-1][j] == w.extend(h, j, z.d)
        for j, r in enumerate(target):
            assert hot[-1][j] >= r, (i, j, fee, r, hot[-1][j])
            stats["retained"] += 1
        stats["heights"] += 1
        if z.tail > 1:
            assert hot[-1][t] == h
            stats["deep"] += 1


def run(count=530, seed=410):
    rng = Random(seed)
    out = Counter()
    for _ in range(count):
        D = rng.randint(1, 6)
        r = rng.randint(1, 5)
        t = Plateau(D, r, 2)
        g = rng.randint(1, r)
        c = rng.choice(
            (t.top[g] + 1, t.top[g + 1], rng.randint(t.top[g] + 2, t.top[g + 1]))
        )
        z = Plateau(D, r, c)
        try:
            check(z, out)
        except:
            print(z, z.g, z.y(), flush=True)
            raise
        out["cases"] += 1
    return out


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
