"""与 right_plateau 相同的双向读写，允许右路上的正末词在非末端重复。"""

from experimental.right_plateau import Right as _Right
from experimental.right_plateau import bt_standard, dt, route, w


class Right(_Right):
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
                if P[-1] and not F:
                    raise ValueError("同额的正末词后还要有实后体")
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


def translate(t, bside=False):
    return Right.read(bside, tuple(t)).at(not bside)
