"""只读三元物理实价，不开 Y 整数词，逐笔核验分组前额、换父和首个未满判据。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import groupby

from experimental import graded_letters_caps as c
from experimental import graded_static as g
from experimental import pulse_caps as p
from experimental.graded_preledger import cases
from full.embedding import bt_standard
from low.native_bt import _word, show_bt

if __package__:
    from .physical_reverse_checks import b_test, cells
else:
    from physical_reverse_checks import b_test, cells

END = (1, 0, 0)


def loc(h, q, i):
    if h:
        assert h[-2][1] < q and h[-2][2] >= i
        if h[-2][2] == i:
            return h
    return h[:-1] + ((0, q, i), END)


def degree(h):
    return h[-2][2]


def rem(W, T):
    assert W < T
    j = 0
    while j < len(W) and W[j] == T[j]:
        j += 1
    return T[j:]


def low_test(h, f):
    if not f:
        return
    d, a = c.split(f)
    assert a and f <= c.ref(h[-2][1], d), ("low upper", h)
    if len(h) > 2:
        assert d < h[-3][2]


@dataclass
class Entry:
    addr: tuple
    payer: int
    actual: tuple
    before: tuple
    D: int | None

    def nominal(self):
        j = degree(self.addr)
        return c.L(j) if j else self.actual


@dataclass
class History:
    pos: int
    events: tuple
    nominal: tuple
    cap: tuple
    mark: tuple | None
    cumul: tuple
    raw: tuple
    parent: tuple


def position(src, b, W, F, strict=True, target=None, st=None):
    """在一位先前实父上，严格进入时验证分档区间，离开时验证弱条件。"""
    q = src.pos
    P = p.BASE
    old = None
    if src.cap:
        assert W <= src.cap, ("over", q)
    for it in src.events:
        if it.addr > b:
            old = it
            break
        if not degree(it.addr):
            assert F.get(it.addr) == it.actual, ("missing", q, it.addr)
        P = p.raise_grade(P, it.nominal())
    assert P <= W, ("early", q, b)
    if old is not None:
        assert W < p.raise_grade(P, old.nominal()), ("late", q, b)
        m = old.payer
        h = old.addr
        if not degree(h):
            assert W == P
            return m, h, "reuse", old, None
    else:
        h = ()
        m = None
    lo = loc(h, q, 0)
    if b < lo:
        assert W == P
        return m, lo, "open", old, None
    assert P < W
    if not strict:
        return m, None, "leave", old, None
    assert lo in F, ("not paid", q, lo)
    f = F[lo]
    d, a = c.split(f)
    D = d + 1
    assert f == c.ref(q, d) and (not h or D <= degree(h)), ("low incomplete", q, d)
    j = 0
    X = p.raise_grade(P, f)
    while j < D and loc(h, q, j + 1) <= b:
        j += 1
        X = p.raise_grade(X, c.L(j))
    assert j < D
    Y = p.raise_grade(X, c.L(j + 1))
    assert X <= W < Y and p.raise_grade(W, c.L(j + 1)) == Y
    if st is not None:
        st["interior"] += 1
    if target and (not h or D < degree(h)):
        assert target <= p.raise_grade(P, c.L(D)), ("ceiling", q, D)
        st["bounded"] += 1
    return m, loc(h, q, j + 1), "high", old, D


def transfer(history, u, r, b, W, F, T, st, depth=0):
    """只用既有历史取得真正付款父以前的定位。允许实际首槽越过另一个全费父。"""
    assert r <= u
    while u > r:
        rec = history[u]
        m = position(rec, b, W, F, False)[0]
        assert m is not None
        k = next(k for k, t in enumerate(rec.cumul) if t > W)
        dest = rec.raw[k][0]
        assert r <= dest <= m < u
        st["hops"] += 1
        position(history[m], b, W, F, True, st=st)
        if dest != m:
            st["special"] += 1
            st["depth"] = max(st["depth"], depth + 1)
            assert W == rec.cap
            transfer(history, m, dest, b, W, F, None, st, depth + 1)
        u = dest
    return position(history[u], b, W, F, True, T, st)


def assign(v, history, st):
    z = v.x
    C = v.c
    u = C[0][0] if C[0][1] else C[1][0]
    start = next((j for j, (_, h) in enumerate(C) if h or j == 2), len(C))
    raw = c.data(C[start:], z)
    cum = v.cum[start:]
    assert raw and cum and all(t > p.BASE for t in cum)
    b = ()
    W = p.BASE
    F = {}
    events = []
    nominal = ()
    cap = ()
    mark = None
    groups = tuple(
        (q, tuple(h for _, h in grp)) for q, grp in groupby(raw, key=lambda x: x[0])
    )
    paid = 0
    for k, (q, U) in enumerate(groups):
        T = c.add(W, U)
        assert cum[paid + len(U) - 1] == T
        info = transfer(history, u, q, b, W, F, T, st)
        while W < T:
            _, h, kind, old, D = info
            first = rem(W, T)[0]
            assert h > b
            if kind == "reuse":
                assert not degree(h)
                f = old.actual
                if T < p.raise_grade(W, f):
                    assert len(rem(W, T)) == 1 and k + 1 == len(groups)
                    f = first
                    st["discount"] += 1
                else:
                    st["inherit"] += 1
            elif kind == "open":
                b0, a = c.split(first)
                D = b0 + bool(a)
                if old:
                    D = min(D, degree(old.addr))
                limit = c.ref(q, D - 1) if D else ()
                f = min(first, limit)
                if not D or f < limit:
                    assert T == p.raise_grade(W, f), ("lower run", z, q, h)
                elif not old or D < degree(old.addr):
                    assert T <= p.raise_grade(W, c.L(D)), ("free overflow", z, q, h)
                st["opened"] += 1
            else:
                assert kind == "high"
                f = c.L(degree(h))
                bound = p.raise_grade(W, f)
                if T < bound or T == bound and k + 1 == len(groups):
                    f = first
                    nominal = (q, D, degree(h))
                    if T < bound:
                        cap = p.raise_grade(W, f)
                        idx = cum.index(cap)
                        assert raw[idx][0] == q and f < c.L(degree(h))
                        mark = (q, cap, raw[idx + 1 :])
                        st["unpaid"] += 1
                    else:
                        assert f == c.L(degree(h)) and len(rem(W, T)) == 1
                st["high"] += 1
            if not degree(h):
                low_test(h, f)
                F[h] = f
            X = p.raise_grade(W, f)
            assert W < X <= T
            # 这笔全费或第一件真实未满以前没有实槽端点。
            assert not any(W < D0 < X for D0 in cum)
            nxt = next(i for i, t in enumerate(cum) if t > W)
            assert raw[nxt][0] == q
            if mark:
                assert c.data(C, z)[start + nxt + 1 :] == mark[2]
                assert X == cum[nxt] and g.fine(q, X)
            elif X in cum:
                assert not g.fine(q, X), ("false mark", z, q, h)
            events.append(Entry(h, q, f, W, D))
            W = X
            b = h
            u = q
            st["events"] += 1
            if nominal:
                break
            if W < T:
                info = position(history[q], b, W, F, True, T, st)
        if nominal:
            break
        assert W == T
        paid += len(U)
    assert mark == g.line(C, z).mark
    if C[0][1]:
        q = C[0][0]
        e = next(v0 for v0 in reversed(events) if v0.payer == q)
        d = degree(e.addr)
        new = None
        if d and d < e.D:
            new = e is not events[-1] or bool(e.actual) or bool(mark and mark[2])
            st["earlyturn" if e is not events[-1] else "lower"] += 1
        if not d and e.addr[-2][1] == q and e.actual:
            new = raw[-1][0] != q
            st["shared" if len(e.addr) > 2 else "private"] += 1
        ori = g.low_gate(C, z, history[q].parent)
        assert new is ori, ("different gate", z, q, e, mark, new, ori)
        st["gate"] += 1
    st["rows"] += 1
    return History(z, tuple(events), nominal, cap, mark, cum, raw, C)


ROOT = History(0, (), (), (), None, (), (), ())


def close_enough(t):
    """只检查读费所需条件，不检查保护投影和任何相同余列后的整棵式。"""
    if __package__:
        from .physical_reverse_checks import require
    else:
        from physical_reverse_checks import require
    rows = tuple(cells(t))
    for v, S in rows:
        b_test(v, S, Counter())
    for v, S in rows:
        x = v.x
        if not v.path[x]:
            continue
        if v.mark:
            u, b, R = v.mark
            if R:
                require(
                    v.body
                    and c.target(b, u, R, x, x + 1, True)
                    <= v.body[0]
                    <= c.target(b, u, R, x, x + 1),
                    "minimum",
                )
            if v.body:
                require(p._force(v.body[0], x, x + 1) <= b, "cap")
        if v.pure:
            require(p._force(v.body[0], x, x + 1) == v.pure, "pure")
        V = (v.c,) + v.body
        for fee in g.local_list(V, 0, x):
            if g.port(v.c, x, fee) is None or fee == v.pure:
                continue
            j = p._high(V, 1, x, fee, x)
            A = V[1:j]
            require(g.cover(A, x, fee, v.path) == A, "fixed")


def physical(t, st):
    history = {}
    ref = {}
    for v, stack in cells(t):
        if not v.x:
            a = ROOT
            r = c.ROOT
        elif v.path[v.x]:
            old = tuple(history[id(x)] for x in stack)
            a = assign(v, old, st)
            r = c.read(v.c, v.x, tuple(ref[id(x)] for x in stack))
            assert tuple((h, F[0]) for h, F in r.slots) == tuple(
                (u.addr, u.actual) for u in a.events
            )
            assert r.open == (not bool(a.cap))
            if r.nominal:
                assert (r.nominal.q, r.nominal.D, r.nominal.e) == a.nominal
            else:
                assert not a.nominal
            if a.mark:
                assert a.mark == (
                    r.marks[-1].x,
                    p.raise_grade(r.marks[-1].P, r.marks[-1].gamma),
                    r.marks[-1].R[1:],
                )
        else:
            a = r = None
        history[id(v)] = a
        ref[id(v)] = r


def audit(d=2, n=120, seed=51, mode=0, limit=100):
    st = Counter()
    for b in cases(d, n, seed, mode):
        if (
            not b
            or not all(b[1:])
            or not bt_standard(b)
            or len(tuple(_word(b))) > limit
        ):
            continue
        U = g.upper(b)
        try:
            close_enough(U)
            physical(U, st)
            st["words"] += 1
        except Exception:
            print("failed", show_bt(b), show_bt(U), flush=True)
            raise
    return dict(st)


def direct(n=7):
    from experimental.domain_checks import extend

    st = Counter()

    def rec(t, n):
        st["visited"] += 1
        try:
            tuple(cells(t))
        except (ValueError, IndexError):
            return
        try:
            close_enough(t)
        except (ValueError, IndexError):
            pass
        else:
            try:
                physical(t, st)
                st["inputs"] += 1
            except Exception:
                print("failed", show_bt(t), flush=True)
                raise
        if n:
            for v in extend(t):
                rec(v, n - 1)

    rec(((),), n)
    return dict(st)


if __name__ == "__main__":
    import sys

    fn = {"bt": audit, "direct": direct}[sys.argv[1]]
    print(fn(*map(int, sys.argv[2:])))
