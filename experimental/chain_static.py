"""从任一通过静态不动点检验的对角起步。见 chain_static.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import static_bt as sb
from full import static_y as sy
from full import theta_bt as tb
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_lift import Outside, Point
from .chain_width import WidthConverter, top_b, top_y


def static_step(A, n):
    c = A[-1]
    if not st.top(c):
        return A[:-1]
    r, k = st.winner(c)
    if k[-1]:
        y = k[-1]
        if y[-1] == 1:
            u = k[:-1] + (y[:-1],) * (n + 1)
        else:
            u = k[:-1] + (wy.step(y, n, check=False),)
        u = max(u, st.top(c[r + 1 :]))
        return A[:-1] + (st.clip(c, u),)
    if not n:
        return A[:-1]
    C = list(A[:-1])
    C.append(A[r] + (k[:-1],) + c[r + 1 :])
    width = len(c) - r
    for i in range(len(c) + 1, len(c) + n * width):
        j = (i - len(c) - 1) % width + r + 1
        C.append(st.copy(C, r, i - j + r, C[j]))
    return tuple(C)


@lru_cache(maxsize=4096)
def present(y):
    """给任意标准 Y 值求同秩有序静态表，不要求它在已换算的 BT 初段。"""
    if not y:
        return ()
    if y <= sb.Y_TOP:
        return sb.table(sb.to_BT(y, check=False))
    if sy.fixed(y):
        return sb.tag(y)
    A = st.rows(sb.tag(y))
    while True:
        g = st.parents(A)
        val = sy.materialize(g)
        if val == y:
            return g
        if val < y:
            raise ArithmeticError("静态上界不足")
        n = 0
        while True:
            B = static_step(A, n)
            v = sy.materialize(st.parents(B))
            if v >= y:
                break
            n += 1
        A = B


@lru_cache(maxsize=512)
def ceiling(levels):
    p = Point.at(levels)
    if levels == (1,) or not sy.fixed(p.y):
        return None
    t = sb.jump(p.b) + (((len(p.b), ()), (0, ())),)
    if not bt_standard(t):
        raise ArithmeticError("对角后的一组未通过实际标准性检查")
    return t, ty.next_fixed(p.y)


class Static(WidthConverter):
    """更早参数可用已知转换器补充。"""

    def __init__(self, lower_y=None, lower_b=None, *, arithmetic=True):
        super().__init__(lower_y, lower_b, arithmetic=arithmetic)
        self.table = lru_cache(maxsize=4096)(self.table)

    def table(self, t):
        if t <= sb.BT_TOP:
            return sb.table(t)
        p = Point.at(cnf.bt_height(t, check=False))
        cap = ceiling(p.levels)
        if cap is None or t > cap[0]:
            return present(self._from(t))
        if t == p.b:
            return sb.tag(p.y)
        if t == cap[0]:
            return sb.tag(cap[1])
        base = p.b
        word = ty.strong(p.y)
        for _, v, prev in tb.pieces(t, start=p.b):
            word = ty.lift(word, self._from(v), raw=True, check=False)
            base = prev
        label = ny.normalize(word)
        if base == t:
            return sb.tag(label)
        form = sb.locate(base, t)
        return sb._wire(base, form, lambda h, _: self._from(h), self.table, label)

    def _from(self, b):
        if b <= sb.BT_TOP:
            return sb.from_BT(b, check=False)
        p = Point.at(cnf.bt_height(b, check=False))
        if b <= top_b(p.b):
            return super()._from(b)
        cap = ceiling(p.levels)
        if cap is not None and b <= cap[0]:
            if b == cap[0]:
                return cap[1]
            return sy.materialize(self.table(b))
        if self.lower_b:
            return self.lower_b(b)
        raise Outside("暂不覆盖 BT 参数 " + show_bt(b))

    def _to(self, y):
        if y <= sb.Y_TOP:
            return sb.to_BT(y, check=False, fast=False)
        p = Point.at(cnf.height(y))
        if y <= top_y(p.y):
            try:
                return super()._to(y)
            except Outside:
                pass
        cap = ceiling(p.levels)
        if cap is not None and y <= cap[1]:
            if y == cap[1]:
                return cap[0]
            # 同父裸串有时能从最后一个数字直接读出。用已证读法复验。
            w = y[-1].bit_length() - 1
            if w >= 5 and 1 << w == y[-1] and w <= len(y) + 2:
                candidate = p.b + (((0, ()), (0, ())), ((len(p.b), ()),) * w)
                if bt_standard(candidate) and self._from(candidate) == y:
                    return candidate
            return bridge._locate(cap[0], y, bt_step, self._from)
        if self.lower_y:
            return self.lower_y(y)
        raise Outside("暂不覆盖 Y 参数 " + plain_y.show_y(y))


def test():
    s = Static()
    count = 0
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        top, y = ceiling(seq)
        assert s.to_BT(y) == top and s.from_BT(top) == y
        print(plain_y.show_y(y), "↔", show_bt(top))
        for j in range(4):
            ft = bt_step(top, j)
            assert s.to_BT(s.from_BT(ft)) == ft
        for w in range(2, 14):
            b = p.b + (((0, ()), (0, ())), ((len(p.b), ()),) * w)
            v = s.from_BT(b)
            assert s.to_BT(v) == b
            g = s.table(b)
            assert sy.materialize(g) == v
            count += 1
    for y in ((1, 3, 9, 1), (1, 3, 9, 2), (1, 4, 2, 6, 4), (1, 3, 9, 2, 5, 14, 4, 6)):
        assert sy.materialize(present(y)) == y
    print("同父裸槽交叉核对", count, "项。")


if __name__ == "__main__":
    test()
