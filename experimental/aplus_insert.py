"""在带一枚弱末位的对前插入一件较小的同高材料。"""

from collections import Counter

from full import weak_y as y

from . import aplus as a
from . import multik as m
from .chain_fair import _all_profiles, _shift
from .pocket_insert import lower


def run(d, T, path):
    old = a.raw(d, (T,), 1, tail=())
    table = y.encode(old, check=False)
    p = 2
    q = 3
    g = 4
    u = 5
    t = 6
    assert table[-1][g]
    U = lower(T, path)
    reduced = old[: t + 1 + len(T)]
    for n in path:
        reduced = y.step(reduced, n, check=False)
    assert reduced == old[: t + 1] + tuple(k + old[u] - 1 for k in U + (1,))
    assert y.bad_root(y.encode(reduced, check=False)[-1]) == q
    loc = len(reduced) - 1
    seam = y.encode(y.step(reduced, 1, check=False)[: loc + 1], check=False)
    assert seam[loc] == table[q] + (m.price(p, q, d, 0), m.Q(0)) + ((),) * (loc - g - 1)
    chosen = list(seam)
    _, prof = _all_profiles(seam)
    for C in table[g:-1]:
        chosen.append(y._copy(prof, chosen, C, q, loc - q))
    small = y.decode(tuple(chosen), check=True)
    assert small[:loc] == reduced[:-1]
    assert small[loc : loc + 4] == a.raw(d, ((1,),), 1)[8:12]
    assert small[loc + 4 : loc + 4 + len(T)] == tuple(k + small[loc + 2] - 1 for k in T)
    # 第二份后体共享旧 q 以前的整段，第一份保留旧材料。
    C = y.encode(y.step(old, 1, check=False), check=False)
    cut = len(C)
    big = list(C)
    r = y.encode(reduced, check=False)
    for h in r[g:]:
        big.append(
            h[:g] + ((),) * (cut - g) + tuple(y.moved(k, g, cut - g) for k in h[g:])
        )
    assert y.bad_root(big[-1]) == q
    end = len(big) - 1
    big[-1] = (
        big[q]
        + (m.price(p, q, d, 0),)
        + ((),) * (cut - g)
        + (m.Q(0),)
        + ((),) * (loc - g - 1)
    )
    _, P = _all_profiles(r)
    for h in C[g : len(old) - 1]:
        p2 = y.moved(h[q], q, end - q)
        lo = min(m.price(p, q, d, 0), P[q].floor(p2))
        mid = (
            (lo,)
            + ((),) * (cut - g)
            + ((m.Q(0) if p2 else ()),)
            + ((),) * (loc - g - 1)
        )
        big.append(h[:q] + mid + tuple(y.moved(k, q, end - q) for k in h[q:]))
    f = tuple(range(g)) + tuple(range(cut, len(big)))
    assert len(f) == len(chosen)
    for j, c in enumerate(chosen):
        assert all(_shift(val, f) <= big[f[j]][f[i]] for i, val in enumerate(c))
    return len(f)


def test():
    c = Counter()
    for d in range(4):
        for t, ns in [
            ((1,), ()),
            ((1, 1), ()),
            ((1, 2), (2,)),
            ((1, 2, 1), ()),
            ((1, 2, 4), (0, 2)),
            ((1, 2, 3, 4), (0, 0, 1)),
        ]:
            c["points"] += run(d, t, ns)
            c["paths"] += 1
    return c


if __name__ == "__main__":
    print(test())
