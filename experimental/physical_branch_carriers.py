"""分解成公用付款及保留字母，核对 A 毕等、C 无增。"""

if __package__:
    from .physical_branch_sets import *
else:
    from physical_branch_sets import *
from full import (
    template_self as ts,
    template_y_weak_epsilon as ep,
    double_code as dc,
    strong as st0,
)
from experimental.strong_crown import open_crown, crown
from experimental.graded_support import doubles, canonical
from functools import lru_cache


@lru_cache(maxsize=4096)
def signals(y):
    return facts(y)


def quick(h):
    return signals((1, 2) + h)


def fuse(seq):
    r = set()
    a = set()
    c = set()
    for f in seq:
        r.update(f.R)
        a.update(f.A)
        c.update(f.C)
    return Signals(r, a, c)


def checkit(F, G, kind, z, st):
    st[kind] += 1
    if F.A != G.A or not G.C <= F.C:
        st["extra" + kind] += 1
        if st["extra" + kind] < 4:
            print("DIFF", kind, F, G, z, flush=True)
        raise AssertionError((kind, z, F, G))


def check_head(h, st):
    F = quick(h)
    if not ts.stable(False, h):
        u = ts.lift(False, h)
        G = fuse([quick(w) for w in u.word + u.high] + [signals(x) for x in u.old])
        checkit(F, G, "lift", h, st)
        for v in u.word:
            checktree(v, st)
        return
    y = (1, 2) + h
    t = g.yread(h)
    a = g.prepare(y)
    m = max((ts.index(False, v) + 1 for v in ts.leaves(False, h)), default=0)
    code = []
    for t0 in doubles(False, t):
        z, _ = g.old.pack(False, t0, m)
        code.append(z)
    C = fuse(quick(v) for v in code)
    events = []
    facts(y, events)
    for kind, d, z, *args in events:
        if z in a.levels:
            (C.A if kind[0] == "A" else C.C).add(d)
    checkit(F, C, "direct", (h, code), st)


def checktree(d, st):
    t = dc.tree(False, d)

    def rec(q):
        yield quick(q.head)
        yield signals(q.exponent)
        for z in q.children:
            yield from rec(z)

    checkit(quick(d), fuse(rec(t)), "tree", (d, t), st)


def checkval(y, st):
    v = ep.cnf(y, "y")
    if not isinstance(v, ep.Atom):
        all0 = tuple(ep.leaves(v))
        checkit(signals(y), fuse(signals(t) for t in all0), "cnf", (y, all0), st)
        return
    t = open_crown(y, check=False)
    checkit(signals(y), signals(t), "crown", (y, t), st)
    w0 = dc.encode(False, t, check=False)
    checkit(signals(t), fuse(quick(v) for v in w0), "double", (t, w0), st)
    for d in w0:
        checktree(d, st)


class Checker(g.Front):
    def __init__(self, st):
        super().__init__(False, check=False)
        self.st = st

    @lru_cache(maxsize=4096)
    def head(self, h):
        check_head(h, self.st)
        return super().head(h)

    @lru_cache(maxsize=4096)
    def value(self, y):
        checkval(y, self.st)
        return super().value(y)


def run(d, n, seed, mode, lim):
    st = Counter()
    a = Checker(st)
    if mode == 8:
        from experimental.bridge_audit import heads

        for h in heads(d, n, seed, lim):
            x = canonical(False, h)
            a.head(x)
    else:
        for y, b in source(d, n, seed, mode, lim):
            t = a.value(y)
            if b:
                assert t == b
    print("done", st)


if __name__ == "__main__":
    run(*map(int, sys.argv[1:]))
