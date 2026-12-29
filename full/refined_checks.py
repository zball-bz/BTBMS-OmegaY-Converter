import sys
from collections import Counter
from random import Random

from experimental.three import total
from full import weak_y as w
from full.refined import Landmarks, solve, standard


def trial(a, n, seed):
    rng = Random(seed)
    st = Counter()
    seen = set()
    for i in range(n):
        b = rng.randint(1, total(a))
        x = (1, a, b)
        v = w.step((1, a, b + 1), 2) if b < total(a) else ()
        c = rng.randrange(1, (v[3] + 1 if len(v) > 3 else 100))
        x += (c,)
        if not standard(x) or x in seen:
            continue
        seen.add(x)
        try:
            z = solve(False, x)
            if z.exact:
                st["exact"] += 1
            else:
                p = Landmarks().coarse(False, x)
                st["better_l"] += int(p.lower.y < z.lower.y)
                st["better_u"] += int(p.upper.y > z.upper.y)
                st["bound"] += 1
            assert z.lower.y <= x <= z.upper.y
            for e in {z.lower, z.upper}:
                assert solve(True, e.b).lower == e
                assert solve(False, e.y).lower == e
                st["anch"] += 1
        except Exception:
            print("FAIL", a, x, flush=True)
            raise
    print(a, st)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        trial(*map(int, sys.argv[1:]))
    else:
        for a in (3, 4, 5, 8):
            trial(a, 165, 28)
