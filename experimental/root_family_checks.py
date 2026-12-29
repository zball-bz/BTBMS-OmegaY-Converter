"""复算独立入口、整段装入、端点递推与内词交换。"""

from full import blocks, strong
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, parse_bt

from . import root_family as family
from .root_stack import Stack
from .root_stack_checks import stacks


def arguments():
    return [
        parse_bt(s)
        for s in (
            "(0)",
            "(0)(0)",
            "(0)(0)(0)",
            "(0)(1)",
            "(0)(1)(0)",
            "(0)(1)(0)(3)",
            "(0)(1,1)",
            "(0)(1,1)(0)",
            "(0)(1,1)(0)(3)",
            "(0)(1^(2))",
            "(0)(1^(2,1))",
        )
    ]


def anchors(maximum=2, width=2, layers=3):
    return sorted(
        (a.bt(), a)
        for a in stacks(maximum, width, layers)
        if len(a.rows) > 1 and a.rows[-1] == (0,)
    )


def audit(maximum=2, width=2, layers=3, *, size=85):
    cases = {a.bt(): a.y() for a in stacks(maximum, width, layers)}
    pure = len(cases)
    base = arguments()
    pool = base
    for b, key in anchors(maximum, width, layers):
        if len(key.y()) > size:
            continue
        for f in pool:
            if f >= b:
                continue
            y = family.to_y(f)
            u = key.graft_bt(f)
            z = family.plant_y(key, y)
            assert bt_standard(u) and wy.standard(z)
            assert family.split_b(u) == (key, f) and family.split_y(z) == (key, y)
            assert family.to_y(u) == z and family.to_bt(z) == u
            assert u not in cases
            cases[u] = z
        pool = list(dict.fromkeys(base + [b]))
    terms = [cases[u] for u in sorted(cases)]
    assert all(a < b for a, b in zip(terms, terms[1:]))
    return len(cases) - pure


def steps(maximum=3, width=2, layers=3):
    endpoints = inside = 0
    base = arguments()
    pool = base
    for b, key in anchors(maximum, width, layers):
        u = key.raw()

        def shift(z, u=u):
            return u[:-2] + tuple(a + u[-2] - 1 for a in z)

        assert key.predecessor().bt() == bt_step(b, 0)
        z = key.predecessor().raw()
        assert z < u[:-1] and normalize(z) == family.to_y(bt_step(b, 0))
        for n in (1, 2):
            z = shift(z)
            assert wy.step(u, n - 1, check=False) < z < wy.step(u, n, check=False)
            assert normalize(z) == family.to_y(bt_step(b, n))
            assert bt_step(b, n) == key.graft_bt(bt_step(b, n - 1))
            assert wy.step(u, n, check=False) == shift(wy.step(u, n - 1, check=False))
            endpoints += 1
        for f in pool:
            if f >= b or not f[-1]:
                continue
            y = family.to_y(f)
            z = blocks.pack_y(family._thin(q) for q in blocks.split_y(y, check=False))
            for n in range(3):
                assert bt_step(key.graft_bt(f), n) == key.graft_bt(bt_step(f, n))
                assert wy.step(shift(z), n, check=False) == shift(
                    wy.step(z, n, check=False)
                )
                inside += 1
        pool = base + [b, bt_step(b, 1)]
    return endpoints, inside


def nested(d=4):
    # 以接连的插入构造新名字，还在名字上作普通自然数次的序数运算。
    from . import fan_epsilon as fe

    f = parse_bt("(0)(1,1)")
    n = 0
    for j in range(2, d + 1):
        key = Stack(((j,), (0,)))
        f = blocks.pack_bt((fe.exp_bt(blocks.pack_bt((f, ((),))), check=False), f))
        for k in range(2):
            f = family.plant_b(key, f)
            y = family.to_y(f)
            assert family.to_bt(y) == f and bt_standard(f) and wy.standard(y)
            src = family.split_y(y)[1]
            raw = key.raw()[:-2] + tuple(
                i + key.raw()[-2] - 1
                for c in blocks.split_y(src, check=False)
                for i in family._thin(c)
            )
            assert strong.standard(raw) and normalize(raw) == y
            n += 1
    return n


if __name__ == "__main__":
    print(audit())
    print(steps())
    print(nested())
