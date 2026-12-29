"""直接树或带旧名的第二层，在真正右路深处恢复相同费用。"""

from dataclasses import dataclass

from experimental import direct_cover as dc
from experimental import direct_words as dt
from experimental import lifted_cover as lc
from experimental import lifted_tree as lt
from experimental import outer_loop as ol
from experimental import same_chain_tables as sp
from full import grades as bt
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable


def restore(H, x, a, lift):
    """读同层 x 以后的实际森林 H。"""
    kids = [[] for _ in range(len(H) + 1)]
    for j, c in enumerate(H, x + 1):
        if not c or not x <= c[0][0] < j:
            raise ValueError("不是同一底树")
        if lift:
            off = 2 if a and len(c) > 2 else 1
            W = tuple(k + int(bool(F)) for p, (k, F) in c[off:])
        else:
            W = tuple(len(h) for p, h in c)
        if not W:
            raise ValueError("缺少词")
        kids[c[0][0] - x].append((W, j - x))

    def rec(v):
        return tuple((V, rec(i)) for V, i in kids[v])

    return rec(0)


@dataclass(frozen=True)
class NestedChain:
    tree: lt.LiftedTree | dt.Direct
    extras: tuple

    @property
    def lift(self):
        return isinstance(self.tree, lt.LiftedTree)

    @property
    def k(self):
        return len(self.extras)

    @property
    def C(self):
        t = tuple(ol.steps(self.tree.rows))
        return t[-2][-1][0] if len(t) > 1 else ()

    @property
    def U(self):
        return self.C + (0,)

    def __post_init__(self):
        r = tuple(ol.steps(self.tree.rows))
        if not self.k or not r or r[-1][-1][0] != self.U:
            raise ValueError("需要实际母价后紧接一裸叶")
        if not self.lift and (
            self.tree.rows[-1][0] == (0,)
            or not self.C
            or not self.C[0]
            and len(self.C) < 3
        ):
            raise ValueError("本版外层要求首层无单裸且末母费高于两裸")
        if self.lift and not self.C:
            raise ValueError("空母价用 Tables")
        for G in self.extras:
            if not dt.valid(G, self.U):
                raise ValueError("新增私段不高于同额词")
            if self.lift and G and G[0][0] > ((self.tree.first or self.tree.d) + 1,):
                raise ValueError("高于开高直接表上限")
        if not w.standard(self.y()) or not bt_standard(self.bt()):
            raise ValueError("需要两侧均标准")

    def raw(self):
        z = self.tree.raw() if self.lift else self.tree.y()
        c = list(w.encode(z, check=False))
        t = w.bad_root(c[-1])
        Q = w.extend((), t, 0)
        for G in self.extras:
            u = len(c) - 1
            dt.emit(c, u, self.U, G)
            c.append(c[u] + (Q,) + ((),) * (len(c) - 1 - u))
        return w.decode(tuple(c))

    def y(self):
        return self.tree.y()[:4] + self.raw()[1:] if self.lift else self.raw()

    def compact(self, n=None):
        if self.lift:
            tree = self.tree
            out = list(tree.compact()[1][0][1][1])
            base = 2
            bare = bt.BARE
        else:
            out = list(self.tree.bt())
            base = 0
            bare = ()
        for j, G in enumerate(self.extras):
            anchor = out[-1][0][0]
            for i in range(1 if n is None or j + 1 < self.k else n + 1):
                x = len(out) + base - 1
                if self.lift:
                    out.extend(lt.priced(G, tree.d, tree.first, 0, x))
                else:
                    dt.output(out, x, G)
                if n is not None and j + 1 == self.k and i == n:
                    break
                if self.lift:
                    z = len(out) + base
                    cost = lt.prefee(tree.d, tree.first, 0, z) + tuple(
                        (k, ()) for k in self.C
                    )
                else:
                    cost = tuple(dt.dm._L(len(out), k) for k in self.C)
                p = x if n is None or j + 1 < self.k else anchor
                out.append(tuple((x, h) for h in cost) + ((p, bare),))
        if not self.lift:
            return tuple(out)
        return ((), ((0, (tree.d, tuple(out))),))

    def bt(self):
        return bt.decode(self.compact()) if self.lift else self.compact()

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要非负整数")
        return bt.decode(self.compact(n)) if self.lift else self.compact(n)

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if len(t) < 2 or not bt_standard(t):
                raise ValueError("需要标准 BT 词")
            lift = len(t) == 2
            if lift:
                if t[0] or len(t[1]) != 1:
                    raise ValueError("外层不是单笔")
                d, H = bt.encode(t)[1][0][1]
                if len(H) < 4 or len(H[0]) not in (2, 3):
                    raise ValueError("长度不足")
                a = H[0][2][1][0] if len(H[0]) == 3 else 0
                base = 2
            else:
                a = base = 0
                H = t

            def word(c):
                if not lift:
                    return tuple(len(h) for _, h in c)
                i = 2 if a and len(c) > 2 else 1
                return tuple(v + int(bool(g)) for p, (v, g) in c[i:])

            u = word(H[-1])
            if not u or u[-1]:
                raise ValueError("末槽非裸")
            path = [len(H) - 1]
            while True:
                p = H[path[-1]][0][0] - base
                if p <= 0 or word(H[p]) != u:
                    break
                path.append(p)
            if len(path) < 2:
                raise ValueError("没有同额")
            path.reverse()
            z = path[0] + 1
            if lift:
                C = bt.decode(((), ((0, (d, H[:z])),)))
                T = lt.LiftedTree.read(True, C)
            else:
                T = dt.read(H[:z], True)
                if not T:
                    raise ValueError("不是直接初段")
            E = tuple(
                restore(H[x + 1 : y], x + base, a, lift) for x, y in zip(path, path[1:])
            )
            o = cls(T, E)
            if o.bt() != t:
                raise ValueError("BT 重写不同")
            return o
        if len(t) < 5 or not w.standard(t):
            raise ValueError("需要标准 Y")
        for lift in (True, False):
            if lift and len(t) < 12:
                continue
            try:
                Y = (1,) + t[4:] if lift else t
                col = w.encode(Y, check=False)
                h = w.peak(col[-1])
                r = w.root(h)
                if not r > 0 or h != w.extend((), r, 0):
                    continue
                line = [i for i, a in enumerate(col[-1]) if a == h] + [len(Y) - 1]
                if len(line) < 3 or line[0] != r:
                    continue
                cut = line[1] + 1
                if lift:
                    T = lt.LiftedTree.read(False, t[: cut + 3])
                else:
                    T = dt.read(Y[:cut])
                if not T:
                    continue
                u = tuple(ol.steps(T.rows))[-1][-1][0]
                E = tuple(
                    sp.readrows(lt.debase(col[:y], x), u)
                    for x, y in zip(line[1:], line[2:])
                )
                o = cls(T, E)
                if o.y() == t:
                    return o
            except (ValueError, IndexError, TypeError):
                continue
        raise ValueError("未命中同额表")

    def branch(self, n, check=True):
        y = w.step(self.raw(), n, check=False)
        b = self.actual(n)
        if check:
            assert b == bt_step(self.bt(), n)
        later = self.extras[:-1] + (self.extras[-1],) * (n + 1)
        if self.lift:
            z = self.tree
            u = lc.init(z, z.d, z.first).reveal()
            last = u.U[-1]
            assert last.M == self.U and last.rows[-1] == (self.U, ())
            c = list(u.S.a)
            p = len(c) - 1
            Q = w.extend((), p, 0)
            h = w.peak(c[-1])
            f = list(u.f)
            tags = list(u.U[:-1]) + [lc.Part(self.U, last.rows[:-1])]
            x = f[-1] + dt.width(last.rows[:-1]) + 1
            for j, H in enumerate(later):
                m = min(j + 1, self.k)
                c.append(c[p] + (Q,) * m + (h,) * (j + 1 - m))
                f.append(x)
                tags.append(lc.Part(self.U + (0,), H))
                x += 1 + dt.width(H)
            J = self.compact(n)[1][0][1]
            D = self.compact(n + 1)[1][0][1]
            B = (
                (),
                ((0, D),),
                ((1, lc.remap(D, 1, 2)),),
                ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
            )
            st = lc.Frame(w.decode(tuple(c)), z.d, B, tuple(f), tuple(tags), z.first, D)
            if check:
                assert st.real() == y
                assert reachable(self.actual(n + 2), bt.decode(B))
            return st.check(check)
        u = dc.State.start(self.tree).reveal().units
        W = u[-1]
        assert W.v == self.U and W.rows[-1] == (self.U, ())
        units = list(u[:-1]) + [dc.Unit(W.y, W.b, self.U, W.rows[:-1])]
        x = len(self.tree.y()) - 1
        l = len(self.tree.bt()) - 1
        for G in later:
            z = dc.Unit(x, l, self.U + (0,), G)
            units.append(z)
            l = z.bend
            p = list(w.encode(y[: x + 1], check=False))
            dt.emit(p, x, self.U, G)
            x = len(p)
        st = dc.State(y, b, tuple(units))
        return st.check() if check else st


def translate(t, bside=False):
    return NestedChain.read(bside, tuple(t)).at(not bside)
