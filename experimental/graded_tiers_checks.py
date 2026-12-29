"""比较两种全局轮序，并按公用祖先坐标检查每次实际移动。"""

from collections import Counter

from low.native_bt import _word, show_bt

from . import graded_letters_caps as g
from . import graded_letters_checks as samples
from . import graded_schedule as stats
from . import graded_tiers as tier
from . import pulse_caps as pc


def inside(t, st=tier.ROOT, start=0):
    for c in t:
        z = len(st)
        st = tier.push(st, c, tier.has(c, st), start)
        if st[-1].name is not None:
            fees = tier.fee(tuple(pc.price(h, z) for _, h in c), st[-1])
            yield st[-1].name, fees
        for _, h in c:
            if h:
                yield from inside(h, st, z + 1)


def census(t):
    level = base = 0
    actual = set()
    for (x, j), prices in inside(t[1:]):
        level = max(x, level)
        for a in prices:
            d, r = g.split(a)
            base = max(base, d + bool(r))
            actual.add(a)
    actual.update(g.L(i) for i in range(base + 1))
    return level, (actual, maxlen(t), base, stats.depth(t))


def maxlen(f):
    return max(
        (max(len(c), max((maxlen(h) for _, h in c if h), default=0)) for c in f),
        default=0,
    )


def inspect(t, st, hard):
    b = g.outer(t, False)
    t = ((),) + g.top(b[1:], (g.ROOT,), False)
    L = []

    def trace(x, H, y):
        if hard:
            old, A = census(x)
            new, B = census(y)
            if new > old:
                raise ArithmeticError(("增加分层", old, new, H))
            stats.stronger(A, B, H, False, st)
            stats.stronger(B, A, H, True, st)
            st["levels"] = max(st["levels"], new, old)
        L.append((x, H, y))

    u = g.orders(t, False, branches="tiers", trace=trace)
    st["rounds"] += len(L)

    def rev(x, H, y):
        if not L or L.pop() != (y, H, x):
            raise ArithmeticError("改动的档位或材料不对应")

    if g.orders(u, True, branches="tiers", trace=rev) != t or L:
        raise ArithmeticError("逆向未恢复")
    if u != g.orders(t, False, branches=False):
        raise ArithmeticError("两种轮序不同")
    st["terms"] += 1


def audit(d=1, n=160, seed=37, size=100, mode=0, hard=1):
    if mode == 1:
        from .graded_support import cases

        src = cases(d, n, seed)
    elif mode == 2:
        from .graded_frozen import family

        src = family(d)
    elif mode == 3:
        from .graded_hidden import pair

        src = (x for k in range(1, d + 1) for v in range(1, k + 1) for x in pair(k, v))
    elif mode == 4:
        from .domain_checks import extensions

        src = extensions(samples.lower(d), n)
    else:
        src = samples.corpus(d, n, seed)
    st = Counter()
    for t in src:
        if not all(t[1:]) or len(tuple(_word(t))) > size:
            continue
        try:
            inspect(t, st, hard)
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
