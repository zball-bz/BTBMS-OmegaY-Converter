"""按层调度，逐项复核实费来源、两边嵌套深度、逆向列宽及升向余字计数。"""

from collections import Counter
from functools import lru_cache

from experimental import graded_coordinates as co
from experimental import graded_letters_caps as G
from experimental import graded_letters_checks as sample
from experimental import pulse_caps as P
from low.native_bt import show_bt


@lru_cache(2**16)
def depth(t):
    if not t:
        return 0
    return 1 + max((depth(h) for c in t for p, h in c), default=0)


@lru_cache(2**16)
def width(t):
    return max(
        (max(len(c), max((width(h) for p, h in c), default=0)) for c in t), default=0
    )


def band(h):
    d, v = G.split(h)
    return (d, v[0][1][0][1] if v and len(v[0]) > 1 else (-1, -1))


def fields(t, bases=(0,)):
    for z, c in enumerate(t, bases[-1]):
        for p, h in c:
            if h:
                yield co.encode(P.price(h, z), bases)
                yield from fields(h, bases + (z + 1,))


def nons(t):
    return {v for v in fields(t) if G.split(v)[1]}


def bare(t, K, stats):
    def visit(u, base):
        ancestors = {}
        for z, c in enumerate(u, base):
            prior = set()
            if c and c[0][0] >= base:
                prior = ancestors[c[0][0]]
            seen = prior.copy()
            n = 0
            for p, h in c:
                if not h:
                    n += 1
                    assert n <= K, ("extra bare", z, K, c)
                else:
                    if n == K:
                        stats["long_run"] += 1
                        assert p in prior, ("no witness", z, K, c)
                    if n:
                        assert c[0][0] > p
                        seen.add(p)
                    n = 0
                    visit(h, z + 1)
            ancestors[z] = seen

    visit(t, 0)


def tail(t, base, a):
    """在一个带保护的动作处，按局部号统计各内层及以后的 C。"""
    pure = not G.split(a)[1]
    out = [0] * depth(t)

    def visit(f, top, j):
        for z, c in enumerate(f, top):
            n = 0
            for p, h in c:
                if not h:
                    continue
                e = P.price(h, z)
                if e > a:
                    n = 0
                if e == a:
                    n += 1
                out[j] = max(out[j], n + int(pure and e < a))
                visit(h, z + 1, j + 1)

    visit(t, base, 0)
    for i in range(len(out) - 2, -1, -1):
        out[i] = max(out[i], out[i + 1])
    return out


def witness(t, i, q, s):
    a = s[-1]
    d, v = G.split(a)
    low = s[:-1] + (G.ref(q, d - 1),) if d and not v else s
    j = P._high(t, i + 1, q, s, q - i)

    def visit(f, base):
        for z, c in enumerate(f, base):
            if any(low <= w <= s for w in P.weights(c, z)):
                return True
            if any(visit(h, z + 1) for p, h in c if h):
                return True
        return False

    return visit(t[i + 1 : j], q + 1)


def inspect(t, stats):
    b = G.outer(t, False)
    b = ((),) + G.top(b[1:], (G.ROOT,), False)
    K = max(2, width(b) + 1)

    def trace(u, s, v):
        assert depth(v) <= depth(u)
        if back:
            assert width(v) <= width(u)
        else:
            bare(v, K, stats)
        new = nons(v) - nons(u)
        for w in new:
            for h in set(s):
                if band(w) == band(h):
                    assert depth(w) > depth(h), ("depth", h, w)
                    stats["nested"] += 1
        stats["letters"] += len(new)
        stats["reverse" if back else "forward"] += 1

    back = False
    c = G.orders(b, False, trace=trace)
    back = True
    assert G.orders(c, True, trace=trace) == b
    stats["input"] += 1


def run(source):
    stats = Counter()
    old = G.process

    def process(t, i, q, x, s, R, force, protected, back, stack=()):
        v = old(t, i, q, x, s, R, force, protected, back, stack)
        if not protected or v == t:
            return v
        assert depth(v) <= depth(t)
        assert witness(v if back else t, i, q, s)
        stats["actions"] += 1
        if back:
            assert width(v) <= width(t)
        else:
            stats["wider"] += int(width(v) > width(t))
            if s[-1]:
                a = tail(t, q - i, s[-1])
                z = tail(v, q - i, s[-1])
                assert len(z) <= len(a) and all(x <= y for x, y in zip(z, a)), (
                    "counts",
                    a,
                    z,
                )
                stats["counts"] += 1
        return v

    G.process = process
    try:
        for t in source:
            if not t or not all(t[1:]):
                continue
            try:
                inspect(t, stats)
            except Exception:
                print("failure", show_bt(t), flush=True)
                raise
    finally:
        G.process = old
    return dict(stats)


def nested_cases():
    from full.embedding import bt_standard

    z = 2
    for d in range(3):
        q = z + d + 1
        for k in range(1, 5):
            H = G.K(z, z) * d + (
                ((z, ()), (0, G.K(q, q) * (d + 1))),
                ((q, G.K(q + 1, q + 1) * d + G.K(q + 1, 0)),) * 2 + ((q, ()),) * k,
            )
            for n in (0, 2):
                t = ((), ((0, G.K(1, 1) * (d + 2)),), ((1, H),) + ((1, ()),) * n)
                assert bt_standard(t)
                yield t


if __name__ == "__main__":
    import sys

    mode, *rest = sys.argv[1:]
    source = (
        nested_cases()
        if mode == "nested"
        else (sample.corpus if mode == "random" else sample.words)(*map(int, rest))
    )
    print(run(source))
