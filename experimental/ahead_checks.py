"""多次同高外名的端点与材料读回。"""

from random import Random

from experimental import aheads as a
from full import weak_y as y
from low.native_bt import bt_step


def test(d, bt, N):
    r = Random(9142)
    unit = () if bt else 1
    step = bt_step if bt else y.step
    for j in range(N):
        n = r.randint(1, 3)
        ar = sorted(r.choices(range(1, 5), k=n), reverse=True)
        heads = []
        for k in ar:
            if heads and heads[-1][0] == k:
                z = r.choice([(), heads[-1][1]])
            else:
                U = a.upper(bt, d, heads, k + 1)
                z = r.choice([(), (unit,), (unit, unit), step(U, 0), step(U, 1)])
            if not heads and k == 1 and not z:
                z = (unit,)
            heads.append((k, z))
        heads = tuple(heads)
        U = a.upper(bt, d, heads, 1)
        base = [(), (unit,), step(U, 0), step(U, 1)]
        ordinary = tuple(sorted(r.choices(base, k=r.randint(0, 2)), reverse=True))
        ds = (
            None
            if j % 2
            else tuple(sorted(r.choices(range(d + 1), k=r.randint(0, 3)), reverse=True))
        )
        try:
            v = a.build(bt, d, heads, ordinary, ds)
            assert a.floor(bt, d, v) == (
                *heads[0],
                len(heads) == 1 and not ordinary and ds is None,
            )
            if ds and ds[-1]:
                V = a.before(bt, d, heads, ordinary, ds)
                assert a.read_before(bt, d, V) == (heads, ordinary, ds)
        except BaseException:
            print("fail", d, bt, j, heads, ordinary, ds, flush=True)
            raise
        assert a.read(bt, d, v) == (heads, ordinary, ds), (
            d,
            bt,
            heads,
            ordinary,
            ds,
            v,
            a.read(bt, d, v),
        )
    return N


def verify():
    for d in range(4):
        for count in range(1, 7):
            a.test(d, count, 5)
    return sum(test(d, bt, 100) for d in range(3) for bt in (False, True))


if __name__ == "__main__":
    print(verify())
