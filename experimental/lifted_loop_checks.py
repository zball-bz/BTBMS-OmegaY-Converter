"""核对保留早父的一组，循环恢复后每次均回付一裸。"""

from collections import Counter
from random import Random

from experimental import lifted_checks as sample
from experimental import lifted_loop as ll
from experimental import lifted_shelf as ls
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step


def test(count=88, dmax=2, steps=12, seed=755293):
    rng = Random(seed)
    s = Counter()
    for d in range(dmax + 1):
        for a in range(d + 1):
            order = {}
            for z in sample.inputs(rng, count, d, a):
                H = z.rows
                if H[-1:] == (ls.leaf,):
                    continue
                x = ll.Loop(d, a, H)
                n = rng.randrange(4)
                y = x.y()
                b = x.bt()
                assert w.standard(y) and bt_standard(b), (x, y)
                order[y] = b
                assert ll.translate(y) == b and ll.translate(b, True) == y
                assert y == normalize(x.raw())
                for i in range(3):
                    assert x.actual(i) == bt_step(b, i)
                    s["branches"] += 1
                f = x.branch(n)
                s["terms"] += 1
                s["inner"] += int(any(body for _, body in H))
                s["same"] += int(H[-1][0] == (0,))
                for j in range(steps):
                    if not f.y:
                        break
                    m = (
                        rng.choice((0, 0, 0, 1, 1, 2))
                        if len(f.real()) < 30 and max(f.real()) < 10**6
                        else 0
                    )
                    check = j < 2 or s["terms"] % 14 == 0
                    f, k = f.move(m, check=check)
                    s["moves"] += 1
                    s[k] += 1
                    s["full"] += int(check)
            assert [order[y] for y in sorted(order)] == sorted(set(order.values()))
    print(dict(s))


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
