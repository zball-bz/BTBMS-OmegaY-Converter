"""在每个常驻同额位置填入给定的直接树。"""

from dataclasses import dataclass

from experimental import lifted_cover as lc
from experimental import lifted_loop as ll
from experimental import lifted_shelf as ls
from experimental import lifted_tree as lt
from experimental import same_chain as sc
from full import grades as bt
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable

dt = lt.dt


def readrows(y, V):
    table = w.encode(y, check=False)
    kids = [[] for x in table]
    for j, c in enumerate(table[1:], 1):
        h = w.bad_root(c)
        if h < 0 or len(c[h]) != 2 or w.root(c[h]) != h:
            raise ValueError("非直接子树")
        kids[h].append((w.degree(c[h]), j))

    def rec(x, v):
        a = ()
        for d, j in kids[x]:
            W = dt.digits(v, d)
            u = rec(j, W)
            h = tuple(r for r in a if r[0] > W)
            if u > h:
                if h != a or u[: len(h)] != h:
                    raise ValueError("不能合并影子")
                a = u
            else:
                a += ((W, u),)
        return a

    return rec(0, V)


@dataclass(frozen=True)
class Tables:
    d: int
    first: int
    blocks: tuple
    tail: tuple = ()

    def __post_init__(self):
        if not self.blocks:
            raise ValueError("需要至少一个常驻位置")
        ll.Loop(self.d, self.first, self.blocks[0])
        for b in self.blocks[1:] + (self.tail,):
            if not dt.valid(b, (0,)) or (b and b[0][0] > ((self.first or self.d) + 1,)):
                raise ValueError("新增表要严格高于单零项且不超过最高标")
        if not w.standard(self.y()) or not bt_standard(self.bt()):
            raise ValueError("需要通过两侧整表标准性")

    @property
    def k(self):
        return len(self.blocks)

    def raw(self):
        z = ll.Loop(self.d, self.first, self.blocks[0])
        c = list(w.encode(z.raw()[:-1], check=False))
        for G in self.blocks[1:] + (self.tail,):
            p = len(c) - 1
            dt.emit(c, p, (0,), G)
            c.append(c[p] + (w.extend((), 5, 0),) + ((),) * (len(c) - 1 - p))
        return w.decode(tuple(c), check=True)

    def y(self):
        return ll.Loop(self.d, self.first).tree.y()[:4] + self.raw()[1:]

    def suffix(self, j, u, v, n):
        a = ()
        x = u
        for F in self.blocks[j:]:
            H = lt.priced(F + (ls.leaf,), self.d, self.first, v, x)
            a += H
            y = x
            x += len(H)
        if n is None:
            return a + lt.priced(self.tail + (ls.leaf,), self.d, self.first, v, x)
        return a + self.final(x, y, v, n)

    def final(self, x, y, v, n):
        A = ()
        for j in range(n + 1):
            H = lt.priced(self.tail, self.d, self.first, v, x)
            A += H
            if j < n:
                u = x + len(H) + 1
                A += (
                    tuple((x, h) for h in ll.lb.stem(self.d, self.first, v, u))
                    + ((y, bt.BARE),),
                )
                x = u
        return A

    def compact(self, n=None):
        h = ll.Loop(self.d, self.first).tree.compact()[1][0][1][1][:1]
        return ((), ((0, (self.d, h + self.suffix(0, 2, 0, n))),))

    def bt(self):
        return bt.decode(self.compact())

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要自然数")
        return bt.decode(self.compact(n))

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("需要单根单槽")
            d, h = bt.encode(t)[1][0][1]
            if len(h) < 3 or len(h[0]) not in (2, 3):
                raise ValueError("缺少原始列")
            a = h[0][2][1][0] if len(h[0]) == 3 else 0
            kids = [[] for _ in h]
            for y, c in enumerate(h[1:], 1):
                if len(c) < 2 or not 0 <= c[0][0] - 2 < y:
                    raise ValueError("内父不合")
                prefix = 2 if a and len(c) > 2 else 1
                v = tuple(i + int(bool(g)) for _, (i, g) in c[prefix:])
                kids[c[0][0] - 2].append((v, y))

            def rec(x):
                return tuple((v, rec(y)) for v, y in kids[x])

            R = rec(0)
            blocks = []
            while R:
                if R[-1][0] != (0,):
                    raise ValueError("缺少全额末裸")
                blocks.append(R[:-1])
                R = R[-1][1]
            if len(blocks) < 2:
                raise ValueError("同额位置不足")
        else:
            if len(t) < 11 or not w.standard(t):
                raise ValueError("需要相应的标准词")
            d = t[1] - 3
            cols = w.encode((1,) + t[4:], check=False)
            q = w.extend((), 5, 0)
            a = w.degree(cols[5][1])
            line = [i for i, h in enumerate(cols[-1]) if h == q] + [len(cols) - 1]
            if len(line) < 3 or line[0] != 5:
                raise ValueError("末路形状不合")
            blocks = []
            for x, y in zip(line, line[1:]):
                blocks.append(readrows(lt.debase(cols[:y], x), () if x == 5 else (0,)))
        obj = cls(d, a, tuple(blocks[:-1]), blocks[-1])
        if obj.at(bside) != t:
            raise ValueError("未命中本族")
        return obj

    def branch(self, n, check=True):
        J = self.compact(n)[1][0][1]
        D = self.compact(n + 1)[1][0][1]
        B = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        y = w.step(
            sc.SameChain(ll.Loop(self.d, self.first), self.k).raw(), n, check=False
        )
        f = [0, 1, 2, 3, 4]
        tags = [None] * 5
        u = 4
        for j, G in enumerate(self.blocks):
            f.append(u)
            tags.append(lc.Part((0, 0) if j else (0,), G))
            u += dt.width(G) + 1
        f.extend(u + i * (1 + dt.width(self.tail)) for i in range(n + 1))
        tags.extend([lc.Part((0, 0), self.tail)] * (n + 1))
        s = lc.Frame(y, self.d, B, tuple(f), tuple(tags), self.first, D)
        if check:
            assert s.real() == w.step(self.raw(), n, check=False)
            assert self.actual(n) == bt_step(self.bt(), n)
            assert reachable(self.actual(n + 2), bt.decode(B))
        return s.check(check)


def translate(t, bside=False):
    return Tables.read(bside, t).at(not bside)
