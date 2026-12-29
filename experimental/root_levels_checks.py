"""收费栈、内项重复、任意次开放再进入的有限复算。"""

from collections import Counter
from itertools import combinations_with_replacement

from full import strong
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, parse_bt

from . import root_family as family
from . import root_family_checks
from . import root_levels as lv
from . import root_reentry as re
from . import strong_crown as crown


def tables(maximum=2, width=2, layers=2, *, bodies=None):
    if bodies is None:
        bodies = (lv.I, lv.I * 2)
    keys = sorted((d, t) for d in range(maximum + 1) for t in ((),) + tuple(bodies))
    rows = [
        tuple(reversed(q))
        for w in range(1, width + 1)
        for q in combinations_with_replacement(keys, w)
    ]

    def generate(prior):
        for r in rows:
            if prior and r > prior[-1]:
                continue
            v = prior + (r,)
            if not prior or prior[-1] > r:
                yield v
            if len(v) < layers and r[-1][0] and not r[-1][1]:
                yield from generate(v)

    yield from generate(())


def audit(maximum=2, width=2, layers=2, *, bodies=None, each=1, limit=130):
    """每项验双向与合并次序。each 决定原生标准性和套用低段接口的额外抽查间隔。"""
    count = Counter()
    prev = ()
    for i, (b, r) in enumerate(
        sorted((lv.bt(r), r) for r in tables(maximum, width, layers, bodies=bodies))
    ):
        assert lv.read_bt(b) == r
        s = lv.rename(r, family.to_y)
        y = lv.raw(s)
        if len(y) > limit:
            count["large"] += 1
            continue
        assert lv.read_raw(y) == s and prev < y
        prev = y
        if each and not i % each:
            assert bt_standard(b) and strong.standard(y)
            z = lv.to_y(b)
            assert z == crown.crown(y, check=False) and lv.to_bt(z) == b
            count["native"] += 1
        count["pairs"] += 1
    return count


def branches(maximum=2, width=2, layers=2, *, bodies=None, limit=110):
    """同时检查纯末次、末内项的后继及低根特殊步。"""
    count = Counter()
    for r in tables(maximum, width, layers, bodies=bodies):
        b = lv.bt(r)
        d, v = r[-1][-1]
        if not (d and not v or v and not v[-1]):
            continue
        y = lv.raw(lv.rename(r, family.to_y))
        if len(y) > limit:
            continue

        def step(n, y=y):
            return wy.step(y, n, check=False)

        for n in range(1, 4):
            q = lv.expand(r, n)
            assert lv.bt(q) == bt_step(b, n)
            z = lv.raw(lv.rename(q, family.to_y))
            if not v:
                k = n - int(r[-1] == ((1, ()),))
                assert z < step(k)
                if k:
                    assert step(k - 1) < z
                count["positive"] += 1
                continue
            k = n + int(len(r) == len(r[-1]) == 1)
            if len(v) > 1:
                assert z == step(k - 1)
                count["repeat"] += 1
                continue
            if d:
                j = k + int(len(r) == 1)
                assert step(j - 1) < z < step(j)
            elif len(r) == 1:
                assert z == step(k - int(len(r[-1]) == 1))
            else:
                assert z <= step(k - 1)
                if k > 1:
                    assert step(k - 2) < z
            count["first"] += 1
    return count


def openings(maximum=2, width=2, layers=2, *, limit=70):
    count = Counter()
    for rows in tables(maximum, width, layers):
        if not re._eligible(rows):
            continue
        b = lv.bt(rows)
        u = lv.raw(lv.rename(rows, family.to_y))
        if len(u) > limit:
            continue
        for n in (1, 2):
            e, z = re.pair(rows, n)
            assert bt_step(b, n) < e <= bt_step(b, n + 1)
            m = n + int(len(rows) == 1)
            assert wy.step(u, m, check=False) < z < wy.step(u, m + 1, check=False)
            count["bracket"] += 1
            if len(z) > limit:
                continue
            assert bt_standard(e) and strong.standard(z)
            assert re.split_bt(e)[0] == b and re.split_y(z)[0] == u
            q = crown.crown(z, check=False)
            assert re.to_y(e) == q and re.to_bt(q) == e
            count["pairs"] += 1
    return count


def alternating(steps=7):
    v = parse_bt("(0)(1^(2,1))")
    sizes = []
    for d in range(1, steps + 1):
        base = ((2 * d,), (2 * d - 1, 0)) if d % 2 == 0 else ((2 * d - 1, 0),)
        base = lv.levels(base)
        stem = re._stem(base)
        t = lv.bt(stem + (((0, v),),))
        new, z = re.pair(base, 1, t)
        y = crown.crown(z, check=False)
        assert re.to_bt(y) == new and re.to_y(new) == y
        v = new
        sizes.append(len(y))
    return tuple(sizes)


def larger():
    return audit(2, 3, 2, bodies=root_family_checks.arguments()[::3], each=300)


def continuations(maximum=2, width=2, layers=2, *, limit=70, repeats=2, each=1):
    """验证内行续写、真实零份及前后两级真支。"""
    counts = Counter()
    for r in tables(maximum, width, layers):
        if not re._eligible(r):
            continue
        b = lv.bt(r)
        rr = lv.rename(r, family.to_y)
        stem = re._stem(r)
        u = lv.raw(rr)
        todo = {stem: None}
        if re._has_prior(r):
            todo[re._prior(r)] = "prior"
        for p in (
            ((0, lv.I),),
            ((0, lv.I * 2), (0, lv.I)),
            (lv.ZERO, lv.ZERO),
            (1,),
            ((1, lv.I), 1),
            ((1, lv.I), (0, lv.I)),
        ):
            try:
                z = lv.levels(stem + (p,))
            except ValueError:
                continue
            todo[z] = None
        for m in (1, 2, 3):
            z = lv.expand(stem, m)
            if re._extends(r, z):
                todo[z] = m
        prior = ()
        for n in range(1, repeats + 1):
            for _, z, mode in sorted((lv.bt(z), z, mode) for z, mode in todo.items()):
                rz = lv.rename(z, family.to_y)
                t = re._new_table(r, n, z)
                y = re._new_word(rr, n, rz)
                if len(y) > limit:
                    counts["long"] += 1
                    continue
                assert re.read_join_bt(t) == (r, n, z)
                assert re.read_join_y(y) == (rr, n, rz)
                assert prior < y
                prior = y
                if each and not counts["pairs"] % each:
                    assert strong.standard(y) and bt_standard(t)
                    standard = crown.crown(y, check=False)
                    assert (
                        re.to_bt(standard, check=False) == t
                        and re.to_y(t, check=False) == standard
                    )
                    counts["native"] += 1
                if mode == "prior":
                    assert re.actual(r, n, check=False) == (t, y)
                    assert t == bt_step(b, n)
                    assert (
                        wy.step(u, n - 1, check=False) < y < wy.step(u, n, check=False)
                    )
                    counts["prior"] += 1
                else:
                    j = n + int(len(r) == 1)
                    assert bt_step(b, n) < t <= bt_step(b, n + 1)
                    assert (
                        wy.step(u, j, check=False) < y < wy.step(u, j + 1, check=False)
                    )
                if type(mode) is int:
                    bt0, z0 = re.pair(r, n, check=False)
                    assert bt_step(bt0, mode) == t
                    m = mode - int(stem[-1] == ((1, ()),))
                    assert (
                        not m or wy.step(z0, m - 1, check=False) < y
                    ) and y < wy.step(z0, m, check=False)
                    counts["child"] += 1
                counts["pairs"] += 1
    return counts


def check_order_only():
    """直接在内项上复制会失去秩，今用三点组后重读内行。"""
    r = lv.levels(((1, 0),))
    stem = re._stem(r)
    u = lv.raw(r)
    v = lv.raw(stem)
    _, j = re.pair(r, 1)
    high = wy.step(j, 1, check=False)
    for n in range(2, 7):
        t = bt_step(lv.bt(stem), n)
        x, old = re.order_pair(r, 1, t)
        e, y = re.pair(r, 1, t)
        assert x == e and old < high
        assert wy.step(j, n - 2, check=False) < y < wy.step(j, n - 1, check=False)
        assert re.graft_y(u, wy.step(v, n, check=False)) < high
    return True


if __name__ == "__main__":
    print(audit())
    print(branches())
    print(openings())
    print(alternating())
    print(continuations())
    print(check_order_only())
