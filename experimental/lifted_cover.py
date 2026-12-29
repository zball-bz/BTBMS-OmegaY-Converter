"""同根开高直接树的逐步上界。物理表使用已收起双列的 full.grades 语法。"""

from dataclasses import dataclass

from experimental import cnf_upper as cn
from experimental import direct_words as dt
from experimental import lifted_tree as lp
from experimental import m_open as op
from experimental import second_diagonal as sd
from experimental.lifted_tree import prefee, priced
from full import grades as bt
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import reachable

bare = bt.BARE


@dataclass(frozen=True)
class Part:
    M: tuple = ()
    rows: tuple = ()
    stem: bool = False

    @property
    def base(self):
        return self.M[:-1] if self.M and (self.stem or self.M[-1] == 0) else self.M

    @property
    def width(self):
        return dt.width(self.rows)


class Frame(sd.sc.Cover):
    def __init__(self, y, d, B, f, U, lev, full):
        super().__init__(y, d, B, f, U, lev)
        self.full = full
        self.U = U

    @property
    def alias(self):
        return max(
            (
                i
                for i in range(1, len(self.y))
                if self.U[i]
                and self.f[i] == self.f[i - 1]
                and self.S.path[i] == self.S.path[i - 1]
            ),
            default=0,
        )

    def asnew(self, y, B, f, U):
        return Frame(y, self.d, B, f, U, self.lev, self.full)

    def owner(self, i):
        # 从最晚一层回查真正的 P_a 单对。旧标记可以进入另一个用户的内层。
        s = self.S
        return next(
            s.src[g]
            for g in reversed(s.path[i])
            if s.a[i][s.src[g]] == wy.extend((), s.src[g], self.lev)
        )

    def basis(self, p):
        return (self.K(p),) + (((self.lev, ()),) if self.lev else ())

    def D(self, p, x):
        return bt.key(remap(self.full, self.f[p], self.f[x]), self.f[x])

    def floor(self, a):
        if not a:
            return ()
        old = self.U[a - 1]
        return self.basis(self.owner(a)) + tuple(
            (i, ()) for i in (old.M if old else ())
        )

    def price(self, x, i, h, s=None):
        s = self.S if s is None else s
        if h and x not in s.t:
            b, k = h[0][1:]
            if self.U[b]:
                u = self.U[b]
                p = self.owner(b)
                assert k <= u.M[-1], (b, u, h, self.y, self.f)
                z = cn.price(h, ((),) * (b + 1), (u.M[-1],))
                return (
                    self.basis(p)
                    + tuple((j, ()) for j in u.M[:-1])
                    + tuple(
                        (j // 2, ()) if not j % 2 else op.named(self.f[a], j // 2)
                        for j, a in z
                    )
                )
        return super().price(x, i, h, s)

    def inner(self, x):
        F = self.B
        start = 0
        for g in self.S.path[x]:
            F = F[self.f[g] - start][1][1][1]
            start = self.f[g] + 1
        return F, start

    def cut(self, x, col=None, offset=None):
        if offset is None:
            offset = self.U[x].width if self.U[x] and col is None else 0

        def go(f, start, path):
            if not path:
                v = self.f[x] + offset - start
                return f[:v] + ((f[v] if col is None else col),)
            u = path[0]
            z = self.f[u] - start
            a, (b, (d, inside)) = f[z][:2]
            return f[:z] + ((a, (b, (d, go(inside, self.f[u] + 1, path[1:])))),)

        return go(self.B, 0, self.S.path[x])

    def real(self):
        cols = []
        ix = []
        for i, c in enumerate(self.S.a):
            p = len(cols)
            ix.append(p)
            a = [()] * p
            for j, h in enumerate(c):
                if h:
                    a[ix[j]] = tuple((0, ix[v], k) for _, v, k in h[:-1]) + (wy.END,)
            cols.append(tuple(a))
            if self.U[i]:
                dt.emit(cols, p, self.U[i].base, self.U[i].rows)
        return wy.decode(tuple(cols), check=True)

    def check(self, cert=False):
        s = self.S
        f = self.f
        assert len(s.a) == len(self.U)
        assert self.cut(len(f) - 1) == self.B if f else self.B == ()
        for g, q in s.marks.items():
            p = s.src[g]
            col = self.col(g)
            assert col[0] == (f[q], remap(self.full, f[p], f[g])) and col[1][0] == f[q]
            if g in s.groups:
                assert self.K(p) < self.J(g) < self.D(p, g)
            else:
                assert self.J(g) == self.K(p)
        for g in s.owners.values():
            seq = [self.J(h) for h in g]
            assert seq == sorted(seq, reverse=True)
        a = 0
        for x, c in enumerate(s.a):
            u = self.U[x]
            if u is not None:
                p = self.owner(x)
                assert dt.valid(u.rows, u.base)
                assert c[p] == wy.extend((), p, self.lev), (x, c, p, u)
                if u.rows:
                    F, b = self.inner(x)
                    assert F[f[x] - b + 1 : f[x] - b + 1 + u.width] == priced(
                        u.rows, self.d, self.lev, f[p], f[x]
                    ), (x, self.y, u)
                if f[x] == f[x - 1] and s.path[x] == s.path[x - 1]:
                    h = self.U[x - 1]
                    if h:
                        assert u.M > h.M and u.rows[: len(h.rows)] == h.rows
                    else:
                        assert x - 1 in s.t
                    a = x
                    continue
            if a:
                assert u and c[a] >= wy.extend((), a, 0), (a, x, u, c, self.U, self.y)
            elif x in s.t:
                p = s.src[s.t[x]]
                assert self.col(x) == ((f[s.t[x]], bare),) + tuple(
                    (f[p], h) for h in prefee(self.d, self.lev, f[p], f[x])
                )
            paths = self.trace(x)
            for i, h in enumerate(c):
                if not h or i < a:
                    continue
                P = self.floor(a) if a and h[0][1] < a else self.price(x, i, h)
                j = f[x]
                while j > f[i]:
                    j = next((p for v, p in paths[j] if v >= P), -1)
                assert j == f[i], (
                    x,
                    i,
                    h,
                    P,
                    a,
                    self.y,
                    self.f,
                    self.U,
                    op.disp(self.B)[:600],
                )
        if a:
            assert a != len(f) - 1
        if cert:
            assert bt_standard(bt.decode(self.B)), op.disp(self.B)
        return self

    def reveal(self):
        u = self.U[-1]
        if not (u and u.rows and u.rows[-1][1]):
            return self
        M, F = u.rows[-1]
        H = u.rows[:-1]
        j = dt.fissure(u.base, M)
        ys = list(self.S.a)
        f = list(self.f)
        U = list(self.U)
        b = f[-1]
        for k in range(j, len(M)):
            p = len(ys) - 1
            v = M[: k + 1]
            own = tuple(t for t in H if t[0][: k + 1] > v) if k + 1 < len(M) else H
            U[-1] = Part(v, own, True)
            dt.child(ys, p, M[k])
            f.append(b if k + 1 < len(M) else b + 1 + dt.width(H))
            U.append(Part(M + (0,), F))
        return self.asnew(wy.decode(tuple(ys)), self.B, tuple(f), tuple(U)).reveal()

    def opening(self, n, boot=False, check=True):
        """末叶的真实下降。若前一点共用同一列，额外取一份并从首缝取位。"""
        u = self.U[-1]
        W, F = u.rows[-1]
        assert not F
        H = u.rows[:-1]
        k = dt.fissure(u.base, W)
        wlen = 1 + dt.width(H)
        yy = list(self.S.a)
        fs = list(self.f[:-1])
        us = list(self.U[:-1])
        b = self.f[-1]
        release = self.alias == len(self.f) - 1
        orig = self.f[-1]
        p = self.owner(len(self.y) - 1)
        if release:
            b += wlen
        for i in range(k, len(W) - 1):
            M = W[: i + 1]
            us.append(Part(M, tuple(r for r in H if r[0][: i + 1] > M)))
            fs.append(b)
            dt.child(yy, len(yy) - 1, W[i])
            b += wlen
        dt.child(yy, len(yy) - 1, W[-1])
        y = wy.step(wy.decode(tuple(yy)), n, check=False)
        A = W[:-1]
        if W[-1]:
            d = W[-1] - 1
            spare = len(u.M) + 1
            terms = (
                prefee(self.d, self.lev, self.f[p], orig + wlen)
                + tuple((e, ()) for e in A)
                + ((d, ()),) * (spare + n)
                + (bare,)
            )
            stop = tuple((orig, h) for h in terms)
            cap = self.cut(-1, stop, wlen)

            def marker(l):
                return A + (d,) * (spare + 1 + l)
        else:
            cap = self.B

            def marker(l):
                return A + (0,)

        turns = n + len(A) - k + int(release)
        B = bt.step(cap, turns)
        for j in range(n + 1):
            fs.append(b + j * wlen)
            us.append(Part(marker(j), H))
        y0 = self.asnew(y, B, tuple(fs), tuple(us))
        if boot:
            # 只保留虚表的活动第二槽，取多一份作第一槽。
            F0 = bt.step(cap, turns + 1)[3][1][1]
            F = bt._move(F0[1], lambda i: 0 if i == 1 else i - 2)
            full = F0[0], F
            Dp = remap(full, 1, 2)
            Dg = remap(full, 1, 3)
            y0 = Frame(
                y,
                self.d,
                ((), ((0, full),), ((1, Dp),), ((2, Dg), B[3][1])),
                tuple(fs),
                tuple(us),
                self.lev,
                full,
            )
            if check:
                orig = self.B[3][1][1]
                orig = (
                    (),
                    (
                        (
                            0,
                            (
                                orig[0],
                                bt._move(orig[1], lambda i: 0 if i == 1 else i - 2),
                            ),
                        ),
                    ),
                )
                assert reachable(bt.decode(orig), bt.decode(y0.B)), (
                    op.disp(orig),
                    op.disp(y0.B),
                )
        elif check:
            assert reachable(bt.decode(self.B), bt.decode(B))
        return y0, "opening" + ("+" if release else "")

    def ordinary(self, n, check):
        x = len(self.y) - 1
        f, s, d = self.f, self.S, self.d
        y = wy.step(self.y, n, check=False)
        c = wy.bad_root(s.a[x])
        cap = None
        U = self.U
        a = self.alias
        drop = c < 0 or not n
        if x in s.t:
            assert not a
            g = s.t[x]
            assert c == s.marks[g]
            q = f[c]
            z = f[g]
            p = s.src[g]
            prev = self.col(g)[1][1][1][: f[x] - z - 1]
            J = (d, prev) if prev else op.unkey(z, self.K(p))
            cut = self.col(g)[:1] + ((q, J),)
            if n:
                cap = self.cut(g, cut + ((q, bare),))
                B = bt.step(cap, n * 2 + 1)
                L = z - q
                f2 = f[:x] + tuple(
                    f[i] + 2 * j * L for j in range(1, n + 1) for i in range(c, x)
                )
                typ = "user"
            else:
                B = self.cut(g, cut)
                f2 = f[:x]
                typ = "user0"
        elif drop and (not a or x - 1 != a):
            f2 = f[:x]
            B = self.cut(x - 1) if x else ()
            typ = "drop"
        else:
            s2 = op.Y(y, d)
            X = f[x]
            q = f[c]
            gap = X - q
            release = False
            if x in s.marks:
                assert not a
                cap = self.cut(x, self.col(x)[:1] + ((q, bare),))
                typ = "mark"
            else:
                Q = self.floor(a)
                W = Q
                if not drop:
                    for i in range(c, x):
                        h = s2.a[x][i]
                        if h and h[0][1] >= a:
                            W = max(W, self.price(x, i, h, s2))
                if s.a[x][c] != wy.extend((), s.roots[x], 0):
                    W = max(W, (op.token,))
                if a:
                    assert c >= a
                assert W < self.price(x, c, s.a[x][c])
                cap = self.cap(x, W, q)
                release = bool(a and a == c and (drop or W == Q))
                typ = "pay"
                if s.path[x] != s.path[c]:
                    typ = "cross"
                if release:
                    typ = "release"
            first = int(release)
            f2 = f[:c] + tuple(
                f[i] + (j + first) * gap for j in range(n + 1) for i in range(c, x)
            )
            B = bt.step(cap, n + first)
        if check and cap is not None:
            assert bt_standard(bt.decode(cap)) and cap <= self.B
        tags = U[:x] + (U[c:x] * n if c >= 0 else ())
        out = self.asnew(y, B, f2, tags)
        if f2:
            out = self.asnew(y, out.cut(len(y) - 1), f2, tags)
        return out, typ

    def move(self, n, boot=False, check=True):
        if type(n) is not int or n < 0 or not self.y:
            raise ValueError("需要非空原始词和非负支号")
        x = self.reveal()
        if x.U[-1] and x.U[-1].rows:
            t, kind = x.opening(n, boot, check)
        else:
            t, kind = x.ordinary(n, check)
        if check:
            assert wy.step(self.real(), n, check=False) == t.real(), (
                self.real(),
                t.real(),
                n,
            )
        if not boot:
            assert t.B < self.B
            if check:
                assert reachable(bt.decode(self.B), bt.decode(t.B))
        return t.check(check), kind


def remap(D, p, x):
    return D[0], bt._move(D[1], lambda i: p if not i else i + x - 1)


def init(z, d, a):
    D = lp.bc(z, d, a)[1][0][1]
    g = remap(D, 1, 3)
    b = ((), ((0, D),), ((1, remap(D, 1, 2)),), ((2, g), (2, g)))
    return Frame(
        lp.ybase(d, a),
        d,
        b,
        (0, 1, 2, 3, 4, 4),
        (None,) * 5 + (Part((), z.rows),),
        a,
        D,
    )
