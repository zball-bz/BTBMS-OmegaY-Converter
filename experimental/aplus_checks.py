"""在各自真实初段中核对同高闭材料的两向公式及界。"""

from collections import Counter
from random import Random

from experimental import aplus as a


def test(N=280):
    result = Counter()
    rng = Random(419)
    for d in range(3):
        a.check(d, 7)
        for bt in [False, True]:
            step = a.bt_step if bt else a.y.step
            unit = () if bt else 1
            top = a.top(bt, d)
            atlas = [(unit,), (unit, unit), a.mk.top(bt, d), step(top, 0), step(top, 1)]
            for i in range(N):
                e = tuple(sorted(rng.choices(atlas, k=rng.randint(1, 3)), reverse=True))
                c = rng.randrange(3)
                b = a.chamber(bt, d, e, c + 1)
                m = tuple(
                    sorted(
                        rng.choices(
                            [(), (unit,), step(b, 0), step(b, 1)], k=rng.randint(0, 2)
                        ),
                        reverse=True,
                    )
                )
                ds = (
                    None
                    if i % 2
                    else tuple(
                        sorted(
                            rng.choices(range(d + 1), k=rng.randint(0, 2)), reverse=True
                        )
                    )
                )
                z = a.build(bt, d, e, c, m, ds)
                assert a.read(bt, d, z) == (e, c, m, ds), (
                    z,
                    e,
                    c,
                    m,
                    ds,
                    a.read(bt, d, z),
                )
                result["bt" if bt else "y"] += 1
    return result


def intervals(n=130):
    from full import weak_y as y
    from low.native_bt import _word

    r = Random(941)
    out = Counter()
    for d in range(3):
        for bt in (True, False):
            upper = a.top(bt, d)
            lower = a.mk.top(bt, d)
            step = a.bt_step if bt else y.step
            for j in range(n):
                term = step(upper, r.randint(1 if bt else 0, 4))
                for k in range(16):
                    if not lower <= term < upper:
                        break
                    x, hit = a.floor(bt, d, term)
                    assert x < term and hit == (
                        a.build(bt, d, (x,), verify=False) == term
                    )
                    out["bt" if bt else "y"] += 1
                    out["off"] += int(not hit)
                    if (len(tuple(_word(term))) if bt else len(term)) > 60:
                        break
                    term = step(term, r.choice((0, 0, 0, 1, 1, 2)))
    return out


if __name__ == "__main__":
    print(test())
    print(intervals(80))
