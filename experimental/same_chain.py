"""同一纯费用词或带 K 的费用词。在末裸处叠加任意有限次相同的新父。"""

from dataclasses import dataclass

from experimental import direct_cover as dc
from experimental import lifted_cover as lc
from experimental import lifted_loop as ll
from experimental import outer_loop as ol
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable


@dataclass(frozen=True)
class SameChain:
    base: ll.Loop | ol.OuterLoop
    extra: int

    def __post_init__(self):
        if type(self.extra) is not int or self.extra < 1:
            raise ValueError("追加次数须为正整数")
        if not w.standard(self.y()) or not bt_standard(self.bt()):
            raise ValueError("需要两侧通过标准性检查")

        if not self.lifted and self.base.rows[-1][0] == (0,):
            SameChain(ol.OuterLoop(self.base.rows[-1][1]), self.extra)

    @property
    def lifted(self):
        return isinstance(self.base, ll.Loop)

    def start(self):
        return self.base.raw()[:-1] if self.lifted else self.base.y()[:-1]

    def raw(self):
        a = w.encode(self.start(), check=not self.lifted)
        t = w.bad_root(a[-1])
        h = w.extend((), t, 0)
        return w.decode(
            a + tuple(a[-1] + (h,) * j for j in range(1, self.extra + 1)), check=True
        )

    def y(self):
        if self.lifted:
            return self.base.tree.y()[:4] + self.raw()[1:]
        return self.raw()

    def sequence(self, n=None):
        # 写完整原词，或已经去掉末一笔以后从紧前列恢复 n 份。
        x = self.base
        j = self.extra if n is None else self.extra - 1
        if self.lifted:
            h = x.tree.compact()[1][0][1][1]
            low = len(h) + 1
            h += tuple(
                tuple((p, r) for r in ll.lb.stem(x.d, x.first, 0, p + 1) + (gr.BARE,))
                for p in range(low, low + j)
            )
            if n is not None:
                anchor = low + j - 1 if j else 2
                h += ll.cycle(x.d, x.first, 0, anchor, low + j, n)
            return ((), ((0, (x.d, h)),))
        v = x.V
        b = x.tree.bt()
        low = len(b) - 1
        b += tuple(
            tuple((p, ol.dt.dm._L(p + 1, g)) for g in v + (0,))
            for p in range(low, low + j)
        )
        if n is not None:
            anchor = b[-1][-1][0]
            b += tuple(
                tuple((p, ol.dt.dm._L(p + 1, g)) for g in v) + ((anchor, ()),)
                for p in range(low + j, low + j + n)
            )
        return b

    def bt(self):
        a = self.sequence()
        return gr.decode(a) if self.lifted else a

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要自然数")
        a = self.sequence(n)
        return gr.decode(a) if self.lifted else a

    def at(self, bside):
        return self.bt() if bside else self.y()

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if bside:
            if len(t) < 2:
                raise ValueError("需要至少两列")
            if len(t) == 2:
                if t[0] or len(t[1]) != 1:
                    raise ValueError("入口不合")
                d, h = gr.encode(t)[1][0][1]
                choices = [
                    (ll.Loop, k, gr.decode(((), ((0, (d, h[:k])),))))
                    for k in range(3, len(h) + 1)
                ]

                def size(k):
                    return len(h) + 1 - k
            else:
                choices = [(ol.OuterLoop, k, t[:k]) for k in range(4, len(t) + 1)]

                def size(k):
                    return len(t) + 1 - k
        else:
            choices = [
                (typ, k, t[:k])
                for k in range(4, len(t) + 1)
                for typ in (ll.Loop, ol.OuterLoop)
            ]

            def size(k):
                return len(t) + 1 - k

        for typ, k, candidate in choices:
            try:
                base = typ.read(bside, candidate)
                obj = cls(base, size(k))
                if obj.at(bside) == t:
                    return obj
            except (ValueError, IndexError, TypeError):
                continue
        raise ValueError("未命中本族")

    def branch(self, n, check=True):
        if check:
            assert self.actual(n) == bt_step(self.bt(), n)
        k = self.extra
        x = self.base
        if not self.lifted:
            u = dc.State.start(x.tree).reveal()
            t = u.units[-1]
            r = dc.Unit(t.y, t.b, t.v, t.rows[:-1])
            start = len(x.tree.y()) - 1
            low = len(x.tree.bt()) - 1
            tail = tuple(
                dc.Unit(start + j, low + j, t.v + (0,), ()) for j in range(k + n)
            )
            st = dc.State(
                w.step(self.raw(), n), self.actual(n), u.units[:-1] + (r,) + tail
            )
            return st.check() if check else st
        D = self.sequence(n + 1)[1][0][1]
        J = self.sequence(n)[1][0][1]
        B = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        core = SameChain(ll.Loop(x.d, x.first), k).raw() if x.before else self.raw()
        y = w.step(core, n, check=False)
        b = 5 + lc.dt.width(x.before)
        f = (0, 1, 2, 3, 4, 4) + tuple(range(b, b + k + n))
        U = (None,) * 5 + (lc.Part((0,), x.before),) + (lc.Part((0, 0), ()),) * (k + n)
        st = lc.Frame(y, x.d, B, f, U, x.first, D)
        if check:
            assert st.real() == w.step(self.raw(), n, check=False)
            assert reachable(self.actual(n + 2), gr.decode(B))
        return st.check(check)


def translate(t, bside=False):
    return SameChain.read(bside, t).at(not bside)
