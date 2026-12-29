"""向前移一层，一对同名高位后在下一层只收两笔裸。"""

from dataclasses import dataclass

from experimental import lifted_cover as lc
from experimental import second_diagonal as sd
from full import grades as gr
from full import weak_y as wy
from low.native_bt import bt_step, reachable

bare = gr.BARE


def stem(d, a, v, base):
    h = sd.sc.K(base, v, d)
    return (h,) + (((a, ()),) if a else ())


def block(d, a, v, y, n):
    """以 y 为 t_0 的实际位置，写 n+1 组末列，不计 y 本人。"""
    rows = []
    for i in range(n + 1):
        k = y + 2 * i
        if i:
            rows.append(((k - 1, bare),) + tuple((v, h) for h in stem(d, a, v, k)))
        rows.append(tuple((k, h) for h in stem(d, a, v, k + 1) + (bare,)))
    return tuple(rows)


@dataclass(frozen=True, order=True)
class LiftedBack:
    d: int
    first: int = 0

    @property
    def earlier(self):
        return sd.SecondDiagonal(self.d, (0,), self.first)

    def raw(self):
        y = self.earlier.raw()
        return y + (y[-1] + self.first + 3,)

    def y(self):
        y = self.earlier.y()
        return y + (y[-1] + self.first + 3,)

    def bt(self):
        h = self.earlier.compact()[1][0][1][1]
        h = h + (((3, bare), (2, bare)),)
        return gr.decode(((), ((0, (self.d, h)),)))

    def at(self, bside):
        return self.bt() if bside else self.y()

    def actual(self, n):
        if type(n) is not int or n < 0:
            raise ValueError("需要非负整数")
        h = self.earlier.compact()[1][0][1][1][:1] + block(self.d, self.first, 0, 2, n)
        return gr.decode(((), ((0, (self.d, h)),)))

    @classmethod
    def read(cls, bside, t):
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("外层形状不合")
            d, h = gr.encode(t)[1][0][1]
            if len(h) != 3 or len(h[0]) not in (2, 3):
                raise ValueError("内层形状不合")
            a = h[0][2][1][0] if len(h[0]) == 3 else 0
        else:
            if len(t) != 11:
                raise ValueError("需要十一位")
            d, a = t[1] - 3, t[-1] - t[-2] - 3
        x = cls(d, a)
        if x.at(bside) != t:
            raise ValueError("未命中本族")
        return x

    def branch(self, n, check=True):
        y = wy.step(self.raw(), n, check=False)
        D = gr.encode(self.actual(n + 2))[1][0][1]
        J = gr.encode(self.actual(n + 1))[1][0][1]
        full = (
            (),
            ((0, D),),
            ((1, lc.remap(D, 1, 2)),),
            ((2, lc.remap(D, 1, 3)), (2, lc.remap(J, 1, 3))),
        )
        f = (0, 1, 2, 3, 4) + tuple(range(6, len(y) + 1))
        tags = (None,) * 5 + tuple(
            lc.Part((0,) * (i % 2 + 1)) for i in range(len(y) - 5)
        )
        if check:
            assert self.actual(n) == bt_step(self.bt(), n)
            assert reachable(self.actual(n + 3), gr.decode(full))
        return lc.Frame(y, self.d, full, f, tags, self.first, D).check(check)


def translate(t, bside=False):
    return LiftedBack.read(bside, tuple(t)).at(not bside)
