"""把第二行公共根和整组标记放到高对角后，见 chain_groups.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import static_bt as sb
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from full.ordinal_y import thin
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_lift import Outside, Point, _unplant
from .chain_static import Static, ceiling, present
from .chain_width import masses


def limits(a, y):
    n = len(a)
    b = sb.jump(a) + (((n, ()), (0, ())), ((n + 2, ()),) * 4)
    v = ny.normalize(ty.strong(y) + (4, 9, 14, 16, 6, 10, 18))
    return b, v


@lru_cache(maxsize=512)
def cap(levels):
    if ceiling(levels) is None:
        return None
    p = Point.at(levels)
    b, v = limits(p.b, p.y)
    if not bt_standard(b):
        raise ArithmeticError("整组上端未通过实际标准性")
    return b, v


def segments(p, b, read):
    """连续的已完成新组和一般低行。遇到不完整新组才启动低级定位。"""
    a = len(p.b)
    reg = {0: (2, 1)}
    y = ty.strong(p.y)
    groups = set()
    pos = {0: 1}
    verify = {}
    while a < len(b):
        c = b[a]
        if not c or c[0][1]:
            raise Outside(("未找到整组根", a))
        q = c[0][0]
        if q == 0:
            if b[a : a + 2] != sb.jump(b[:a])[a:]:
                if not b < sb.jump(b[:a]):
                    raise Outside(("超出未满一组", a))
                break
            reg = {0: (2, 1), a: (4, 2, 1)}
            pos[a] = len(y)
            groups.add(a)
            y += ty.GROUP
            a += 2
            continue
        if q not in reg:
            raise Outside(("裸父不在活动栈中", q))
        reg = {i: s for i, s in reg.items() if i <= q}
        if len(c) == 1:
            t, end = _unplant(b, q, a)
            if not t:
                raise Outside("不允许空的附着")
            y += tuple(x + reg[q][0] for x in thin(read(t)))
            del reg[q]
            a = end
            continue
        if len(c) > 3 or any(i in groups for i, h in c[1:]):
            raise Outside(("外部高行接触", a))
        reg[a] = masses(c, reg)
        pos[a] = len(y)
        verify[len(y)] = tuple(pos[j] for j, h in c)
        y += (reg[a][0],)
        a += 1
    if verify:
        rows = wy.rows(y, check=False)
        for i, parents in verify.items():
            if tuple(q for h, q in rows[i]) != parents or any(
                wy.degree(h) for h, q in rows[i]
            ):
                raise ArithmeticError("相对外表行父未能原样读回")
    s = ny.normalize(y)
    if not sy.fixed(s):
        raise ArithmeticError("整组前缀不在共同不动点类")
    return b[:a], s


class Groups(Static):
    def __init__(self, lower_y=None, lower_b=None, *, arithmetic=True):
        super().__init__(lower_y, lower_b, arithmetic=arithmetic)
        self._view = lru_cache(maxsize=4096)(self._view)

    def _view(self, t):
        p = Point.at(cnf.bt_height(t, check=False))
        a, s = segments(p, t, self._from)
        if a == t:
            return sb.tag(s), s
        form = sb.locate(a, t)
        return sb._wire(a, form, lambda v, _: self._from(v), self.table, s), None

    def table(self, t):
        if t <= sb.BT_TOP:
            return sb.table(t)
        p = Point.at(cnf.bt_height(t, check=False))
        low = ceiling(p.levels)
        if low is None or t <= low[0]:
            return super().table(t)
        high = cap(p.levels)
        if t == high[0]:
            return sb.tag(high[1])
        if t > high[0]:
            return present(self._from(t))
        return self._view(t)[0]

    def _from(self, b):
        if b <= sb.BT_TOP:
            return super()._from(b)
        l = cnf.bt_height(b, check=False)
        low = ceiling(l)
        if low is None or b <= low[0]:
            return super()._from(b)
        high = cap(l)
        if b == high[0]:
            return high[1]
        if b > high[0]:
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("暂不覆盖 BT 参数 " + show_bt(b))
        g, y = self._view(b)
        return y if y is not None else sy.materialize(g)

    def _to(self, y):
        if y <= sb.Y_TOP:
            return super()._to(y)
        l = cnf.height(y)
        low = ceiling(l)
        if low is None or y <= low[1]:
            return super()._to(y)
        high = cap(l)
        if y > high[1]:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("暂不覆盖 Y 参数 " + plain_y.show_y(y))
        if y == high[1]:
            return high[0]
        return bridge._locate(high[0], y, bt_step, self._from)


def test():
    s = Groups()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        b, y = cap(seq)
        assert s.to_BT(y) == b and s.from_BT(b) == y
        print(plain_y.show_y(y), "↔", show_bt(b))
        for i in range(6):
            t = bt_step(b, i)
            v = s.from_BT(t)
            assert s.to_BT(v) == t
            if i:
                p = Point.at(seq)
                raw = ty.strong(p.y) + ty.GROUP + (6, 10, 18)
                assert ny.normalize(wy.step(raw, i - 1, check=False)) == v


if __name__ == "__main__":
    test()
