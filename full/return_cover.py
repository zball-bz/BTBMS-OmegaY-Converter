"""多次回父后的 Y 正支及其全部已取后裔。运行 cover 检查。"""

from collections import Counter
from dataclasses import dataclass
from random import Random
from sys import argv
from time import perf_counter

from experimental import cnf_upper as cn
from experimental import middle_cover as old
from experimental.fork_rows_cover import o, write
from experimental.middle_relay import one
from experimental.positive_triangle import Triangle
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard

from .return_rows import Relay, cat


def fold(c):
    w = []
    for v in c:
        while w and w[-1] < v:
            w.pop()
        w.append(v)
    return tuple(w)


class Chart:
    def __init__(self, q, a, pos):
        self.q = q
        self.pos = pos
        self.a = a
        self.ps = tuple(map(cn.summary, a))
        self.high = {}
        self.marks = {}
        self.gamma = {}
        self.info = []
        d, r = q.d, q.copies
        for j, c in enumerate(a):
            assert self.ps[j] <= q.levels
            for p, h in enumerate(c):
                if h != one(p, d + 1) or not self.last(p):
                    continue
                chain = (p,) + tuple(i for i in range(p + 1, j) if c[i] == h)
                assert j not in self.high and len(chain) <= r + 1
                self.high[j] = chain
                if len(chain) == r + 1:
                    self.marks[j] = (chain, 0)
            scan = {}
            for i, h in enumerate(c):
                if i not in self.marks:
                    continue
                chain, k = self.marks[i]
                p = chain[0]
                high = one(p, d + 1)
                if h < w.extend(high, i, 0):
                    continue
                assert len(h) == 3 and h[0] == high[0] and w.root(h) == i, (
                    "full mark",
                    j,
                    i,
                    h,
                )
                scan.setdefault((chain, k), []).append(w.degree(h))
            scan = {b: fold(ds) for b, ds in scan.items()}
            self.info.append(scan)
            for (chain, k), ds in scan.items():
                assert ds <= q.groups[k][1], ("too many", chain, k, ds, q.groups[k])
                for m in range(k):
                    assert scan.get((chain, m)) == q.groups[m][1], (
                        "shorter",
                        j,
                        chain,
                        k,
                        m,
                        ds,
                        scan,
                    )
                if (
                    j in self.high
                    and k + 1 < len(q.groups)
                    and ds == q.groups[k][1]
                    and self.high[j] == chain[: 1 + q.groups[k + 1][0]]
                ):
                    assert j not in self.marks, ("multiple", j)
                    self.marks[j] = (chain, k + 1)
            if j in self.marks:
                ch, k = self.marks[j]
                self.gamma[j] = scan.get((ch, k), ())
                assert self.gamma[j] < q.groups[k][1], (
                    "overflow",
                    j,
                    ch,
                    k,
                    self.gamma[j],
                )

    def last(self, p):
        return old.Chart.last(self, p)

    def price(self, x, i, h):
        if not h:
            return ()
        p, k = h[0][1:]
        q = self.q
        d = q.d

        def vec(h):
            return cn.price(h, ((),) * (h[0][1] + 1), (d,)) if d else ()

        def name(t):
            return ((2 * d + 1, t),)

        pre = cn.word(q.head)
        L = ((2 * d, 0),) if d else ()

        def prefix(g):
            ch, t = self.marks[g]
            return pre + name(ch[-1]) + L + cat(cn.word(l) for u, l in q.groups[:t])

        if not self.last(p):
            v = cn.price(h, self.ps, q.levels)
        elif k <= d:
            v = pre + name(p) + vec(h)
        elif len(h) == 2:
            if x in self.marks and i in self.high[x][q.stop :]:
                v = prefix(x) + cn.word(q.groups[self.marks[x][1]][1])
            else:
                v = pre + ((2 * d + 2, 0),)
        else:
            g = h[1][1]
            assert self.high[g][0] == p
            if g in self.marks:
                ch, t = self.marks[g]
                v = prefix(g) + cn.price(
                    h[1:], (self.gamma[g],) * (g + 1), q.groups[t][1]
                )
            else:
                v = pre + name(g) + vec(h[1:])
        return tuple(
            o.named(self.pos[p], k // 2) if k % 2 else (k // 2, ()) for k, p in fold(v)
        )


def example(rng, D=2, width=3, nn=3):
    d = rng.randrange(D + 1)
    r = rng.randint(1, nn + 1)
    els = sorted(rng.sample(range(r), rng.randint(1, min(r, nn))), reverse=True)
    s = rng.randint(0, els[-1])
    P = tuple(
        sorted(
            (rng.randint(d + 1, d + 2) for _ in range(rng.randrange(3))), reverse=True
        )
    )

    def seq():
        return tuple(
            sorted(
                (rng.randrange(d + 1) for _ in range(rng.randint(1, width))),
                reverse=True,
            )
        )

    return Relay(P + (d + 1,), tuple((i, seq()) for i in [r] + els), s)


def cover(N=300, seed=321, D=3, width=3, nn=3, cert=25):
    rng = Random(seed)
    out = Counter()
    start = perf_counter()
    for t in range(N):
        v = example(rng, D, width, nn)
        assert w.standard(v.y()) and bt_standard(v.bt())
        assert v.form() == Triangle(v.table()).form()
        out["groups", len(v.groups)] += 1
        for n in range(3):
            try:
                verify = cert and t % cert == 0
                y = initial(v, n, verify).check(out)
                out["starts"] += 1
                if verify:
                    out["verified_starts"] += 1
                for j in range(18):
                    if not y.a:
                        break
                    k = 0 if len(y.a) > 25 else rng.choice((0, 0, 1, 2, 1, 3))
                    check = verify and j < 2
                    if check and k and w.bad_root(y.a[-1]) >= 0:
                        out["verified_steps"] += 1
                    y = y.step(k, check).check(out)
                    out["steps"] += 1
            except:
                print("FAIL", t, v, n, j if t else None, flush=True)
                raise
        if (t + 1) % 100 == 0:
            print(t + 1, out, round(perf_counter() - start, 2), flush=True)
    print("DONE", out, round(perf_counter() - start, 2), flush=True)


@dataclass
class State:
    v: Relay
    a: tuple
    f: tuple
    pos: tuple

    def check(self, out):
        t = Chart(self.v, self.a, self.pos)
        assert len(self.a) == len(self.pos)
        assert not self.a or self.pos[-1] + 1 == len(self.f)
        assert all(i < j for i, j in zip(self.pos, self.pos[1:]))
        front = []
        for x, c in enumerate(self.f):
            row = []
            Q = ()
            for p, h in c:
                Q = o.add(Q, gr.key(h, x))
                row.append((p, Q))
            front.append(row)
        for x, c in enumerate(self.a):
            for i, h in enumerate(c):
                if not h:
                    continue
                P = t.price(x, i, h)
                z = self.pos[x]
                while z > self.pos[i]:
                    z = next((p for p, U in front[z] if U >= P), -1)
                assert z == self.pos[i], (
                    self.v,
                    x,
                    i,
                    h,
                    P,
                    z,
                    self.pos,
                    o.disp(self.f[:18]),
                )
                out["fees"] += 1
        return self

    def step(self, n, cert=False):
        v = self.v
        x = len(self.a) - 1
        ch = Chart(v, self.a, self.pos)
        c = w.bad_root(self.a[-1])
        a = raw.step(self.a, n)
        pos = self.pos[:-1]
        if n and c >= 0:
            W = max(ch.price(x, i, a[x][i]) for i in range(c, x))
            assert W < ch.price(x, c, self.a[x][c])
            d = self.pos[-1] - self.pos[c]
            f = write(self.f, self.pos[c], W, n, cert)
            pos += tuple(i + j * d for j in range(1, n + 1) for i in self.pos[c:-1])
        else:
            f = self.f
        return State(v, a, f[: pos[-1] + 1] if pos else (), pos)


def initial(v, n, cert=False):
    m = v.width
    s = v.stop
    T = v.span
    p = v.p
    M = (n + 1) * (m + 1) - 1
    a = raw.step(v.table(), n)
    if not s:
        first = (p + T - 1) // T
        b = first * T
        f = v.branch(M + first)
    elif not p:
        f = v.branch(M)
        b = 0
    else:
        w0 = s + (M + 1) * T
        f = v.branch(M + 1)[: w0 + 1]
        count = (p + w0 - 1) // w0
        b = count * w0
        # 不同父上可升次，保留物理槽，但写入时必须使用正规化查询。
        price = gr.strength(f[-1][:-1], w0)
        f = write(f, 0, price, count + 1, cert)
    pos = tuple(range(b - p, b + s))
    for i in range(n + 1):
        z = b + s + i * (m + 1) * T
        pos += tuple(range(z, z + T)) + tuple(z + k * T for k in range(1, m + 1))
    assert pos[-1] < len(f)
    f = f[: pos[-1] + 1]
    if cert:
        assert bt_standard(gr.decode(f)) and gr.decode(f) < v.bt()
    return State(v, a, f, pos)


if __name__ == "__main__":
    cover(*map(int, argv[1:]))
