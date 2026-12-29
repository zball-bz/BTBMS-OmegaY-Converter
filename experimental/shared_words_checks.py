"""非增的共享闭材料，逐支、真插入和双向识别的复算。"""

from collections import Counter
from random import Random

from experimental import p2_price as p
from experimental import shared_words as s
from experimental.pocket_insert import Replay, one
from full import weak_y as y
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, reachable


def initialize(d, mats):
    seed = s.skeleton(d, len(mats))
    u = p.State(seed, d, {3 + 2 * j: t for j, t in enumerate(mats)})
    assert u.real() == s.raw(d, mats)
    return u


def run(d, mats, n0, ns):
    u = initialize(d, mats)
    typ, u = u.move(n0)
    assert typ in ("ordinary", "open", "price")
    seq = [u]
    kinds = []
    for j in ns:
        if len(u.y) > 26 or len(u.real()) > 44 or not u.y or u.y[-1] > 10**7:
            break
        typ, u = u.move(j)
        seq.append(u)
        kinds.append(typ)
    levels = sorted(
        {normalize(x) for u in seq for x in u.bags.values()}
        | {normalize(x) for x in mats}
        | {()}
    )
    num = {x: i for i, x in enumerate(levels)}
    items = [p.Chart(u, num) for u in seq]

    def J(t):
        return p.entry(d, ((),) * (num[normalize(t)]))[1][1]

    # 实表只用品级次序，末根的前驱和本根在已使用品级中相邻。
    root = p.bound(d)[1][:1]
    prior = tuple(J(t) for t in mats[:-1])
    base = ((), root + prior + (J(mats[-1]),))
    assert bt_standard(base)
    amt = n0 + 2 if mats[-1] else n0 + 4
    b = bt_step(base, amt)
    cap = ((), b[1][:-1] + ((0, ()),))
    assert reachable(base, cap)
    b = bt_step(cap, items[0].s.width - 1)
    assert items[0].covers(b)
    for n, typ, x, z in zip(ns, kinds, items, items[1:]):
        b = p.advance(x, z, b, n, typ, check=True)
    return Counter(kinds)


def test(N=50):
    r = Random(498)
    atlas = [
        (),
        (1,),
        (1, 1),
        (1, 1, 1),
        (1, 2, 1),
        (1, 2, 4, 1),
        (1, 2, 5, 8, 1),
        (1, 2, 4, 4, 1),
    ]
    for d in range(4):
        c = Counter()
        for _ in range(N):
            mats = tuple(
                sorted(r.choices(atlas, k=r.randint(2, 5)), key=normalize, reverse=True)
            )
            n0 = r.randrange(4)
            if mats[-1] and not n0:
                n0 = 1
            ns = [r.choice((0, 0, 0, 0, 1, 1, 1, 2)) for i in range(15)]
            try:
                v = run(d, mats, n0, ns)
            except:
                print("fail", d, mats, n0, ns, flush=True)
                raise
            c.update(v)
            c["paths"] += 1
            if not mats[-1]:
                c["empty"] += 1
        print(d, c, flush=True)


def initial(d, mats, n):
    seed = s.skeleton(d, len(mats))
    P = p.State(seed, d, {3 + 2 * j: t for j, t in enumerate(mats)})
    assert P.real() == s.raw(d, mats)
    typ, U = P.move(n + 2)
    stop = len(U.y) - (4 if mats[-1] else 2)
    if mats[-1]:
        assert stop % 2 == 0
    bags = {g - 1: t for g, t in U.bags.items() if g < stop}
    f = []
    idx = 0
    for j in range(stop + 1):
        f.append(idx)
        idx += 1 + len(bags.get(j - 1, ()))
    raw = U.real()
    assert raw[f[-1] + 1] >= raw[f[-1]] + 2
    v = raw[: f[-1] + 1] + (raw[f[-1]] + 2,)
    es = y.encode(U.y[: stop + 1], check=False)
    r = Replay(d, es, v, tuple(f), bags, stop - (2 if mats[-1] else 1), ())
    r.check()
    return r


def exercise(d, mats, n=4):
    r = initial(d, mats, n)
    act = [x for x in r.bags]
    target = act[1] if len(act) > 1 else r.plain()[0]
    r.allocate(4)
    # 首个共同源准备，选在第一套以后。
    r.fire(1, target, one(1, d + 1))
    c = target
    q0 = min(t for t in r.bags if t > c)
    r.fire(q0)
    q1 = min(t for t in r.bags if t > c)
    r.fire(c, q1, one(c, d + 1))
    z = next(t for t in r.bags if r.bags[t] and t > c)
    r.add(z, (0,) * (len(r.bags[z]) - 1))
    r.close(next(i for i in r.plain() if i < r.marker))
    return len(r.y), len(r.bags)


def inversion(total=300):
    c = Counter()
    r = Random(0)
    ydata = [
        (),
        (1,),
        (1, 1),
        (1, 2),
        (1, 2, 4),
        (1, 3),
        (1, 3, 3),
        (1, 3, 6),
        (1, 3, 8),
        (1, 3, 8, 9, 2, 5, 13, 21),
    ]
    bdata = [(), ((),), ((), ()), ((), ((0, ()),)), ((), ((0, ()), (0, ())))]
    for d in range(3):
        for bt, datum in [(False, ydata), (True, bdata)]:
            for i in range(total):
                m = tuple(sorted(r.choices(datum, k=r.randint(1, 7)), reverse=True))
                z = s.build(bt, d, m)
                assert s.read(bt, d, z) == m
                c["bt" if bt else "Y"] += 1
    return c


def physical():
    c = Counter()
    for d in range(3):
        for k in [(), (1,), (1, 2, 1)]:
            for m in [[(1, 2, 5), k], [(1, 2, 7, 8), (1, 2, 4), k]]:
                L, n = exercise(d, m)
                c["length"] = max(c["length"], L)
                c["kept"] += n
                c["paths"] += 1
    return c


if __name__ == "__main__":
    print(inversion())
    print(physical())
    test(150)
