"""联合高位换段树的实表核验。"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from random import Random

from experimental.crest_path_checks import complete, measure
from experimental.crest_path_checks import draws as crests
from experimental.deep_tree import Arm, Charge, DeepTree, Row, form
from experimental.deep_tree_cover import Grove, o, val, word
from experimental.sibling_checks import body
from experimental.sibling_path_checks import draws as branches
from full import grades as gr
from low.native_bt import _prefix, _word, bt_step


def draws(d,n,g,top=False):
    pool = branches(d, 50 * n, g) if d else None
    peaks = crests(d, 50 * n, g)

    def entry():
        if top and g.randrange(2):
            T=Charge(d+1,(),d+1)
            L=(T,)*g.randint(1,3)
            if g.randrange(3):
                L+=(Charge(d,(g.randint(0,d),),g.randint(d,d+1)),)
            if g.randrange(2):L+=(Charge(0,(),1),)
            return Row(d,L)
        case=g.randint(0,5)
        if case < 3:
            return Row(d, next(peaks).qs)
        if case == 3:
            return Row(d, (Charge(d, (d,) * g.randint(1, 3), d + 1),))
        if d:
            return Row(d, next(pool).qs)
        return Row(0, (Charge(0, (), 1),) * 2)

    def get(depth):
        maxq = Charge(d, (d,) * (depth + 6), d + 1)
        if top:maxq=Charge(d+1,(),d+1)
        arms=[Arm(Row(d,(maxq,)*(depth+6 if top else 1)))]
        for i in range(g.randint(0, 2)):
            arms.append(Arm(entry()))
        if depth:
            for _ in range(g.choice((1, 1, 2))):
                q = entry()
                last = q.qs[-1]
                if last.kind != "+":
                    q = (
                        Row(d, q.qs + (Charge(0, (), 1),))
                        if last > Charge(0, (), 1)
                        else Row(d, (Charge(0, (), 1),))
                    )
                arms.append(Arm(q, get(depth - 1)))
        else:
            arms.append(Arm(entry()))
        arms.sort(key=lambda t: form((t,)), reverse=True)
        return tuple(arms)

    for _ in range(n):
        yield DeepTree(get(g.choice((1, 1, 2))))


class Probe:
    def __init__(self, z):
        self.d = z.d
        self.rows = {}

        def visit(t):
            if t in self.rows:
                return
            self.rows[t] = tuple(form(t[:j])[1:] for j in range(len(t) + 1))
            for arm in t:
                if arm.kids:
                    visit(arm.kids)

        visit(z.roots)
        self.bound = lru_cache(5500)(self._bound)
        self.calc = lru_cache(4300)(self._calc)

    def _bound(self, t, n):
        return gr.step(form(t), n)[1:]

    def _calc(self, T):
        g = []
        for t, v in self.rows.items():
            j = bisect_right(v, T) - 1
            if j == len(t):
                continue
            u = t[: j + 1]
            H = v[j]
            assert T[: len(H)] == H
            a, b = -1, 0
            while T > self.bound(u, b):
                a, b = b, 2 * b + 1
                assert a <= len(T) + 2
            while a + 1 < b:
                k = (a + b) // 2
                if T <= self.bound(u, k):
                    b = k
                else:
                    a = k
            g.append((u, len(H), b))
        return tuple(g)

    def inspect(self, f, st, prior=(), path=()):
        d = self.d
        base = len(prior)
        stack = list(prior)
        layers = list(path)
        for i, c in enumerate(f):
            x = i + base
            t = body(f, i, base)
            T = gr._move(t, lambda v, x=x: v - x)
            sc = self.calc(T)
            st["bounds"] += len(sc)
            stack.append([sc, []])
            layers.append(x)
            W = ()
            for j, (p, h) in enumerate(c):
                W = o.add(W, gr.key(h, x))
                st["slots"] += 1
                assert W < (o.named(x, d),)
                for V, H, k in stack[p][0]:
                    r = x if p >= base else layers[p]
                    if p < r <= p + H:
                        st["skip"] += 1
                        continue
                    arm = V[-1]
                    z = arm.row
                    C = gr.strength(z.G(x, p), x)
                    if z.m == z.absorbed:
                        q = z.qs[0]
                        if q.kind == "-":
                            limit = C[:-1] + word((q.k - 1,) * k)
                            assert W <= limit
                            st["solo_minus"] += 1
                        else:
                            assert W <= C[:-1]
                            if W == C[:-1]:
                                if arm.kids:
                                    assert T <= self.bound(arm.kids, k)
                                else:
                                    assert k and T <= self.bound(V, k - 1)
                                st["solo"] += 1
                        continue
                    assert W <= C
                    if W != C:
                        continue
                    u, b = measure(z, t, x, p)
                    if u == z.m - 1 and not arm.kids:
                        assert b <= k
                    stack[x][1].append((p, u, b, k, V))
                    st["candidate"] += 1
                for a, u, b, k, V in stack[p][1]:
                    if p >= base and x <= p + u - V[-1].row.absorbed:
                        assert not t
                        st["sealed"] += 1
                        continue
                    arm = V[-1]
                    z = arm.row
                    q = z.qs[u]
                    A = val(d, 0 if q.direct else q.h, a) + word(q.L[:-1])
                    if q.kind == "-":
                        assert W < A + word((q.k - 1,) * (b + 1))
                        st["negative"] += 1
                    elif q.kind == "=":
                        assert W <= A
                        if W == A and c[j + 1 :] == complete(z, q, x, p, a)[len(A) :]:
                            assert measure(z, t, x, a) < (u, b)
                            st["loop"] += 1
                    else:
                        E = A + word(q.L[-1:])
                        assert W <= E
                        if W == E:
                            Z = gr.strength(c, x)
                            D = max(E, val(d, q.i - 1, a))
                            assert Z <= D
                            if Z == D and u == z.m - 1:
                                if arm.kids:
                                    assert T <= self.bound(arm.kids, k)
                                    st["inside"] += 1
                                else:
                                    assert k and T <= self.bound(V, k - 1)
                                    st["another"] += 1
                if h[1]:
                    self.inspect(h[1], st, stack, layers[:base] + [x] * (i + 1))


def run(D=2,N=8,S=30,seed=941,top=False):
    g = Random(seed)
    st = Counter()
    for d in range(D + 1):
        for z in draws(d,N,g,top):
            path = []
            try:
                y, b = z.terms()
                assert (
                    z
                    == DeepTree.parse(z.label())
                    == DeepTree.read(True, b)
                    == DeepTree.read(False, y)
                )
                st["inputs"] += 1
                if not d and not top:
                    from experimental.alias138 import get

                    assert get(False).value(y) == b and get(True).value(b) == y
                    st["cross"] += 1
                p = Probe(z)
                for n in range(3):
                    a = Grove.make(z)
                    path = []
                    for j in range(S):
                        if not a.pos:
                            break
                        a.check(st)
                        k = (
                            n
                            if not j
                            else 0
                            if len(a.f) > 92 or len(a.full) > 60
                            else g.choice((0, 0, 0, 1, 1, 2))
                        )
                        path.append(k)
                        cert = len(a.f) < 26 and not st["steps"] % 233
                        a = a.move(k, st, cert)
                        st["steps"] += 1
                    f = bt_step(b, n)
                    assert gr.encode(f, check=False)[1:] == p.bound(z.roots, n)
                    for _ in range(S):
                        if not f:
                            break
                        p.inspect(gr.encode(f, check=False), st)
                        st["checks"] += 1
                        f = bt_step(f, g.choice((0, 0, 0, 1, 2, 3)))
                        v = len(tuple(_word(f)))
                        if v > 850:
                            break
                        if v > 115 or v > 8 and g.random() < 0.1:
                            f = _prefix(f, g.randint(1, v - 1))
            except Exception:
                print("FAIL", z.label(), st, path, flush=True)
                raise
    return st


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
