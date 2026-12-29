"""正次数的末次重复。末位的私人表非空时，保留最后一枚地址的实际位置。"""

from dataclasses import dataclass

from experimental import charged_tip_inner as ic
from experimental import charged_tip_outer as oc
from experimental import right_plateau as rp
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step, reachable


def recover(T):
    """相邻同词的后体超过前段时，补回在 Y 中压掉的重复前段。"""
    path = [(h[:-1], h[-1][0]) for h in rp.route(T)]
    for i in range(len(path) - 1, 0, -1):
        H, V = path[i - 1]
        S, W = path[i]
        if V == W and H < S:
            path[i - 1] = (S, V)
    return rp.path(path)


def read_y(t, inner):
    if inner:
        a = w.encode((1,) + t[4:], check=False)
        r = rp.parse_y(w.encode(rp.lt.debase(a, 5), check=False))
        return r, t[1] - 3, w.degree(a[5][1])
    return rp.parse_y(w.encode(t, check=False)), None, 0


@dataclass(frozen=True)
class Tip(rp.Right):
    def __post_init__(self):
        if self.inner:
            if (
                type(self.d) is not int
                or type(self.a) is not int
                or not 0 <= self.a <= self.d
            ):
                raise ValueError("内层需要 d≥a≥0")
        elif self.a or not self.rows or self.rows[-1][0] == (0,):
            raise ValueError("首层不能为单裸")
        path = tuple(rp.route(self.rows))
        if len(path) < 2:
            raise ValueError("需要一对同额正次")
        V = path[-1][-1][0]
        if not V or not V[-1] or len(path[-1]) < 2:
            raise ValueError("末次为正且有非空早表")
        if self.inner and V[0] > (self.a or self.d):
            raise ValueError("本入口不越过首个早纯次")
        r = sum(t[-1][0] == V for t in path)
        if r < 2:
            raise ValueError("需要重复")
        P = ()
        for i, t in enumerate(path):
            W, F = t[-1]
            B = t[:-1]
            if not W or not W[-1]:
                raise ValueError("本版在真正右路上只取正数词")
            if self.inner and t[0][0] > ((self.a or self.d) + 1,):
                raise ValueError("超过内层最高档")
            if i > len(path) - r:
                if W != P or not rp.dt.valid(B, P):
                    raise ValueError("同费以前的早表必须较高")
            else:
                if not rp.dt.valid(B + ((W, ()),), P):
                    raise ValueError("普通行不合")
                if i < len(path) - r and F > tuple(a for a in B if a[0] > W):
                    raise ValueError("普通后体上界")
                if i == len(path) - r and B and B[-1] == (W, ()):
                    raise ValueError("同一正末已有孤立叶")
            P = W
        if not bt_standard(self.bt()):
            raise ValueError("BT 未通过标准性")
        original = super().y()
        y = original if w.standard(original) else normalize(self.raw())
        v, k, j = read_y(y, self.inner)
        if (k, j) != (self.d, self.a) or v != self.rows and recover(v) != self.rows:
            raise ValueError("规范化后另需解析")
        object.__setattr__(self, "_y", y)

    def y(self):
        return self._y

    @property
    def W(self):
        return tuple(rp.route(self.rows))[-1][-1][0]

    def compact(self):
        orig = super().compact()
        d = self.W[-1] - 1
        if self.inner:
            h = orig[1][0][1][1]
            i = len(h)
            p = h[-1][0][0]
            s = h[p - 2][0][0]
            K = (d, (((i + 1, gr.BARE), (s, gr.BARE)),))
            h = h[:-1] + (h[-1][:-1] + ((p, K),) + h[-1][-1:],)
            return ((), ((0, (self.d, h)),))
        i = len(orig) - 1
        p = orig[-1][0][0]
        s = orig[p][0][0]
        L = rp.dt.dm._L(i, d)
        K = L + (((i, ()), (s, ())),)
        return orig[:-1] + (orig[-1][:-1] + ((p, K),) + orig[-1][-1:],)

    @classmethod
    def read(cls, bside, t):
        t = tuple(t)
        if not bside:
            if not t or not w.standard(t):
                raise ValueError("需要标准 Y")
            for inner in (False, True):
                try:
                    v, k, j = read_y(t, inner)
                except (ValueError, IndexError, TypeError):
                    continue
                for rows in (v, recover(v)):
                    try:
                        u = cls(rows, k, j)
                    except (ValueError, IndexError, TypeError):
                        continue
                    if u.y() == t:
                        return u
            raise ValueError("没有保留的末次私表")
        if len(t) < 2 or not t[-1] or not bt_standard(t):
            raise ValueError("需要真表")
        if len(t[-1]) >= 2:
            o = cls(rp.dt.decode_bt(t[:-1] + (t[-1][:-2] + t[-1][-1:],)))
        else:
            if len(t) != 2 or t[0]:
                raise ValueError("不是内层入口")
            d, H = gr.encode(t)[1][0][1]
            if len(H) < 2 or not H[-1]:
                raise ValueError("缺少内层")
            a = H[0][2][1][0] if len(H[0]) == 3 else 0
            r = rp.nc.restore(H[1:-1] + (H[-1][:-2] + H[-1][-1:],), 2, a, True)
            o = cls(r, d, a)
        if o.bt() != t:
            raise ValueError("末高不是指定开高")
        return o

    def branch(self, n, check=True):
        if type(n) is not int or n < 0:
            raise ValueError("需要自然数")
        c, U, _ = self._lay()
        m = n + 1
        y = w.step(self.raw(), n, check=False)
        s = U[-1].b
        gap = U[-1].bend - s
        conf = self.W, -m
        final = U[-1].rows
        if self.inner:
            h = gr.step(self.compact(), m + 3)[1][0][1][1]
            cap = ((), ((0, (self.d, h[:-1] + (h[-1][:-1] + ((s - 2, gr.BARE),),))),))

            def body(l):
                t = gr.step(cap, l)[1][0][1][1]
                return self.d, t[: s - 4 + l * gap]

            J = body(m)
            D = body(m + 1)
            B = (
                (),
                ((0, D),),
                ((1, rp.lc.remap(D, 1, 2)),),
                ((2, rp.lc.remap(D, 1, 3)), (2, rp.lc.remap(J, 1, 3))),
            )
            if check:
                assert reachable(self.bt(), gr.decode(B))
            tags = (
                (None,) * 5
                + tuple(ic.Ticket(u.v, u.rows, u.stem) for u in U[:-1])
                + tuple(ic.Ticket(self.W + (0,), final, False, i + 1) for i in range(m))
            )
            f = (
                (0, 1, 2, 3, 4)
                + tuple(u.b for u in U[:-1])
                + tuple(s + i * gap for i in range(m))
            )
            items = (
                tuple(range(5))
                + tuple(u.y for u in U[:-1])
                + tuple(U[-1].y + i * (len(c) - 1 - U[-1].y) for i in range(m))
            )
            A = w.encode(y, check=False)
            pos = {x: i for i, x in enumerate(items)}
            cols = tuple(
                tuple(
                    tuple((0, pos[p], k) for _, p, k in A[x][j][:-1]) + (w.END,)
                    if A[x][j]
                    else ()
                    for j in items[:i]
                )
                for i, x in enumerate(items)
            )
            state = ic.Frame(w.decode(cols), self.d, B, f, tags, self.a, D, conf)
            assert state.real() == y
            return state.check(check)
        src = bt_step(self.bt(), m + 3)
        cap = src[:-1] + (src[-1][:-1] + ((s, ()),),)
        b = bt_step(cap, m)[: s + m * gap]
        if check:
            assert reachable(self.bt(), b)
        old = tuple(oc.Unit(q.y, q.b, q.v, q.rows, q.stem) for q in U[:-1])
        end = tuple(
            oc.Unit(
                U[-1].y + j * (len(c) - 1 - U[-1].y),
                s + gap * j,
                self.W + (0,),
                final,
                False,
                j + 1,
            )
            for j in range(m)
        )
        return oc.State(y, b, old + end, conf, check).check()


def translate(t, bside=False):
    return Tip.read(bside, t).at(not bside)
