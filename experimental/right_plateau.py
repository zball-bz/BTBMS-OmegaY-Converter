"""严格增价的直接表和右路上有限多段相等的零次收尾。"""

from dataclasses import dataclass

from experimental import direct_cover as dc
from experimental import direct_words as dt
from experimental import lifted_cover as lc
from experimental import lifted_loop as ll
from experimental import lifted_tree as lt
from experimental import nested_chain as nc
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable


def parse_y(cols):
    kids = [[] for c in cols]
    for i, c in enumerate(cols[1:], 1):
        p = w.bad_root(c)
        if p < 0 or len(c[p]) != 2:
            raise ValueError("非单对主根")
        kids[p].append((c[p], i))

    def rec(p, V):
        T = ()
        for h, q in kids[p]:
            own = w.root(h) == p
            W = dt.digits(V, w.degree(h)) if own else V
            F = rec(q, W)
            H = tuple(e for e in T if e[0] > W)
            real = not own or any(t[0] == W for t in F)
            if F > H and not real:
                if T != H or F[: len(H)] != H:
                    raise ValueError("影子不是早表前段")
                T = F
            else:
                T += ((W, F),)
        return T

    return rec(0, ())


def route(T):
    while T:
        yield T
        T = T[-1][1]


def path(steps):
    B = ()
    for G, W in reversed(steps):
        B = G + ((W, B),)
    return B


def own(p, j=0):
    return w.extend((), p, j)


@dataclass(frozen=True)
class Right:
    rows: tuple
    d: int | None = None
    a: int = 0

    @property
    def inner(self):
        return self.d is not None

    def __post_init__(self):
        if self.inner:
            if (
                type(self.d) is not int
                or type(self.a) is not int
                or not 0 <= self.a <= self.d
            ):
                raise ValueError("需要 d≥a≥0")
        elif self.a or not self.rows or self.rows[-1][0] == (0,):
            raise ValueError("普通首表不得在单裸上")
        P = ()
        m = 0
        for T in route(self.rows):
            H = T[:-1]
            W, F = T[-1]
            if not W or W < P or not dt.valid(H, P):
                raise ValueError("早表不合")
            if self.inner and T[0][0] > ((self.a or self.d) + 1,):
                raise ValueError("高于第二层上限")
            if W == P:
                if P[-1]:
                    raise ValueError("相等的费用词须以零结尾")
                if (
                    not P[-1]
                    and not self.inner
                    and (len(P) < 2 or not P[0] and len(P) < 4)
                ):
                    raise ValueError("普通末零入口的前价须高于两裸")
                m += 1
            else:
                if not dt.valid(H + ((W, ()),), P):
                    raise ValueError("末位不是合格费用词")
                if F and F[-1][0] != W and F > tuple(x for x in H if x[0] > W):
                    raise ValueError("非同额行高于相应早表")
            P = W
        if not m:
            raise ValueError("没有同价段")
        if not w.standard(self.y()) or not bt_standard(self.bt()):
            raise ValueError("两边未通过标准检查")

    def compact(self):
        if self.inner:
            z = ll.Loop(self.d, self.a)
            h = z.tree.compact()[1][0][1][1][:1]
            h += lt.priced(self.rows, self.d, self.a, 0, 2)
            return ((), ((0, (self.d, h)),))
        b = [()]
        dt.output(b, 0, self.rows)
        return tuple(b)

    def bt(self):
        return gr.decode(self.compact()) if self.inner else self.compact()

    def _lay(self):
        if self.inner:
            base = lt.ybase(self.d, self.a)
            c = list(w.encode(base, check=False))
            b = 4
        else:
            c = [()]
            b = 0
        U = []
        x = len(c) - 1
        V = ()
        root = -1
        R = list(route(self.rows))
        gap = max(j for j, t in enumerate(R) if j and t[-1][0] == R[j - 1][-1][0])
        leaves = None
        for j, T in enumerate(R):
            H = T[:-1]
            W, F = T[-1]
            if j > gap:
                U.append(dc.Unit(x, b, V + (0,), T))
                dt.emit(c, x, V, T)
                break
            if W == V:
                U.append(dc.Unit(x, b, V + (0,), H))
                dt.emit(c, x, V, H)
                if not F:
                    leaves = root
                c.append(c[x] + (own(root, W[-1]),) + ((),) * (len(c) - 1 - x))
                x = len(c) - 1
                b += 1 + dt.width(H)
            else:
                k = dt.fissure(V, W)
                for l in range(k, len(W)):
                    header = W[: l + 1]
                    high = (
                        tuple(t for t in H if t[0][: l + 1] > header)
                        if l + 1 < len(W)
                        else H
                    )
                    U.append(dc.Unit(x, b, header, high, True))
                    dt.emit(c, x, header[:-1], high)
                    root = x
                    x = dt.child(c, x, W[l])
                    if l + 1 == len(W):
                        b += 1 + dt.width(H)
            V = W
        return tuple(c), tuple(U), leaves

    def raw(self):
        return w.decode(self._lay()[0], check=True)

    def y(self):
        if self.inner:
            return ll.Loop(self.d, self.a).tree.y()[:4] + self.raw()[1:]
        return self.raw()

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if not bt_standard(t) or len(t) < 2:
                raise ValueError("需要本段标准项")
            if len(t) == 2:
                if t[0] or len(t[1]) != 1:
                    raise ValueError("早项形状不合")
                d, h = gr.encode(t)[1][0][1]
                if len(h) < 3:
                    raise ValueError("第二层太短")
                a = h[0][2][1][0] if len(h[0]) == 3 else 0
                obj = cls(nc.restore(h[1:], 2, a, True), d, a)
            else:
                obj = cls(dt.decode_bt(t))
            if obj.bt() != t:
                raise ValueError("BT 重写不同")
            return obj
        if not t or not w.standard(t):
            raise ValueError("需要标准 Y")
        for inner in (False, True):
            try:
                if inner:
                    a = w.encode((1,) + t[4:], check=False)
                    r = parse_y(w.encode(lt.debase(a, 5), check=False))
                    z = cls(r, t[1] - 3, w.degree(a[5][1]))
                else:
                    z = cls(parse_y(w.encode(t, check=False)))
                if z.y() == t:
                    return z
            except (ValueError, IndexError, TypeError):
                continue
        raise ValueError("未命中")

    def branch(self, n, check=True):
        y = w.step(self.raw(), n, check=False)
        C, U, r = self._lay()
        if r is not None:
            q = U[-1]
            U = U + tuple(
                q.shifted(i * (len(C) - 1 - q.y), i * (1 + dt.width(q.rows)))
                for i in range(1, n + 1)
            )
        if not self.inner:
            if r is None:
                return dc.State(self.raw(), self.bt(), U).check().step(n)
            s = dc.State(y, bt_step(self.bt(), n), U)
            return s.check() if check else s
        tags = (None,) * 5 + tuple(lc.Part(u.v, u.rows, u.stem) for u in U)
        f = (0, 1, 2, 3, 4) + tuple(u.b for u in U)
        a = [i for i in range(5)] + [u.y for u in U]
        data = C if r is None else w.encode(y, check=False)
        ref = {p: i for i, p in enumerate(a)}
        cols = tuple(
            tuple(
                tuple((0, ref[p], k) for _, p, k in data[i][j][:-1]) + (w.END,)
                if data[i][j]
                else ()
                for j in a[:x]
            )
            for x, i in enumerate(a)
        )
        if r is None:
            D = self.compact()[1][0][1]
            J = D
        else:
            D = gr.step(self.compact(), n + 1)[1][0][1]
            J = gr.step(self.compact(), n)[1][0][1]
        B = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        s = lc.Frame(w.decode(cols), self.d, B, f, tags, self.a, D)
        if r is None:
            return s.move(n, boot=True, check=check)[0]
        if check:
            assert s.real() == y
            assert reachable(bt_step(self.bt(), n + 2), gr.decode(B))
        return s.check(check)


def translate(t, bside=False):
    return Right.read(bside, tuple(t)).at(not bside)
