"""在对角右侧读取二、三槽父列。见 chain_width.md。"""

from __future__ import annotations

from full import normal_y as ny
from full import ordinal_y as oy
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_lift import Outside, Point, _first_block, _seed, _unplant, move, sum_b
from .chain_tree import TreeConverter


def top_b(a, width=4):
    if width not in (2, 3, 4):
        raise ValueError("仅实现宽度 2 至 4")
    z = len(a)
    return a + (((0, ()), (0, ())), ((z, ()),) * width)


def top_y(s, width=4):
    if width not in (2, 3, 4):
        raise ValueError("仅实现宽度 2 至 4")
    return ny.normalize(_seed(s) + {2: (4, 7), 3: (4, 8), 4: (4, 8, 16)}[width])


def masses(c, register):
    row = [1]
    for i in range(len(c) - 1, -1, -1):
        p, h = c[i]
        if h or p not in register or i >= len(register[p]):
            raise Outside(("标记行父不在栈内", p, i))
        row.append(row[-1] + register[p][i])
    return tuple(reversed(row))


def marked_raw(b, p, read):
    a = len(p.b)
    raw = _seed(p.y)
    if b[:a] != p.b:
        raise Outside("未找到初始对角列")
    reg = {0: (2, 1)}
    while a < len(b):
        c = b[a]
        if not c or c[0][1] or c[0][0] not in reg:
            raise Outside(("不是已挂起的裸父", a))
        parent = c[0][0]
        reg = {j: h for j, h in reg.items() if j <= parent}
        if 2 <= len(c) <= 3:
            reg[a] = masses(c, reg)
            raw += (reg[a][0],)
            a += 1
            continue
        if len(c) != 1:
            raise Outside(("宽度不在范围内", a))
        v, end = _unplant(b, parent, a)
        if not v:
            raise Outside("空的分支实参")
        q = read(v)
        if not parent:
            if end != len(b):
                raise Outside("普通幂的主体已经结束")
            return oy.exp_omega(ny.normalize(raw + q))
        raw += tuple(x + reg[parent][0] for x in oy.thin(q))
        del reg[parent]
        a = end
    return raw


class WidthConverter(TreeConverter):
    def _from(self, b):
        if b < cnf.left((1,)):
            return bridge.from_BT(b, check=False)
        n = _first_block(b)
        if n < len(b):
            return self._from(b[:n]) + self._from(move(b[n:], -n))
        p = Point.at(cnf.bt_height(b, check=False))
        if b == p.b:
            return p.y
        cap = top_b(p.b)
        if b >= cap:
            if b == cap:
                return top_y(p.y)
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("暂不覆盖 BT 参数 " + show_bt(b))
        return ny.normalize(marked_raw(b, p, self._from))

    def _to(self, y):
        if y < (1, 3):
            return bridge.to_BT(y, check=False)
        if 1 in y[1:]:
            return sum_b(*(self._to(s) for s in oy.components(y)))
        p = Point.at(cnf.height(y))
        if y == p.y:
            return p.b
        for width in (2, 3, 4):
            end = top_y(p.y, width)
            if y <= end:
                break
        else:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("暂不覆盖 Y 参数 " + plain_y.show_y(y))
        z = top_b(p.b, width)
        if y == end:
            return z
        if self.fast and width == 2:
            try:
                return super()._to(y)
            except Outside:
                pass
        while True:
            out = self._from(z)
            if out == y:
                return z
            if out < y:
                raise ArithmeticError("上界小于目标")
            l, r = -1, 0
            while self._from(bt_step(z, r)) < y:
                l, r = r, max(1, 2 * r)
            while l + 1 < r:
                k = (l + r) // 2
                if self._from(bt_step(z, k)) < y:
                    l = k
                else:
                    r = k
            z = bt_step(z, r)
