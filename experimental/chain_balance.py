"""公共根与自名整组之后的任意有限行。条件和证明见 chain_balance.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_lift import Outside, Point, _unplant
from .chain_splice import MARK, Splice, append
from .chain_width import masses

ROOT = "q"
HEAD = "F"
PLAIN = None


@lru_cache(maxsize=512)
def top(levels):
    p = Point.at(levels)
    x, u = len(p.b), len(p.b) + 3
    t = append(p.b) + (((x, ()), (0, ())), ((u, (((u + 1, ()),),)),))
    if not bt_standard(t):
        raise Outside("公共根有限行上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11))


def cut(base, b):
    """取至最后一个完整可见位置，余项落在下一枚整组内部。"""
    names = {0: 0}
    cols = [()]
    roles = [ROOT]
    i = len(base)
    while i < len(b):
        c = b[i]
        if not c or c[0][0] == 0:
            t = append(b[:i])
            if t != b[: len(t)]:
                if not b < t:
                    raise Outside("未完成段超出实际上端")
                break
            names = {0: 0, i: len(cols)}
            cols.append(((0, ()), (0, ())))
            roles.append(HEAD)
            i = len(t)
            continue
        q = c[0][0]
        if q not in names or any(h for _, h in c):
            raise Outside(("未识别的可见列", i))
        names = {j: k for j, k in names.items() if j <= q}
        if len(c) == 1:
            v, end = _unplant(b, q, i)
            if not v:
                raise Outside("应有非空附着森林")
            cols.append(((names[q], ()),))
            roles.append(v)
            del names[q]
            i = end
            continue
        if any(j not in names or roles[names[j]] == HEAD for j, h in c[1:]):
            raise Outside(("高行付款越过组头", i))
        names[i] = len(cols)
        cols.append(tuple((names[j], ()) for j, h in c))
        roles.append(PLAIN)
        i += 1
    return tuple(cols), tuple(roles), i


def balance(cols, roles):
    if not st.ordered(cols):
        raise Outside("可见表无序")
    a = st.rows(cols)
    tags = list(roles)
    i = 0
    while i < len(a):
        if tags[i] is PLAIN:
            s = st.ONE * (len(st.top(a[i])) + 1)
            end = st.end(a, i, s)
            if end > i:
                a = st.split(a, i, s, end)
                tags.insert(i + 1, PLAIN)
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果无序")
    return st.parents(a), tuple(tags)


def read_columns(y0, cols, roles, read):
    reg = {0: (2, 1)}
    pos = {0: 1}
    raw = ty.strong(y0)
    checks = {}
    for i in range(1, len(cols)):
        c = cols[i]
        role = roles[i]
        pos[i] = len(raw)
        if role == HEAD:
            if c != ((0, ()), (0, ())):
                raise ArithmeticError("组头被改动")
            reg[i] = (4, 2, 1)
            raw += MARK
        elif role is PLAIN:
            reg[i] = masses(c, reg)
            checks[len(raw)] = tuple(pos[j] for j, _ in c)
            raw += (reg[i][0],)
        else:
            if len(c) != 1:
                raise ArithmeticError("弱块的挂接被改变")
            m = reg[c[0][0]][0]
            raw += tuple(x + m for x in oy.thin(read(role)))
    if checks:
        rows = wy.rows(raw, check=False)
        for i, expected in checks.items():
            if tuple(j for h, j in rows[i]) != expected or any(
                wy.degree(h) for h, j in rows[i]
            ):
                raise ArithmeticError(("实际行父未通过", i, expected, rows[i]))
    y = ny.normalize(raw)
    if not sy.fixed(y):
        raise ArithmeticError("完整记账的读数未通过共同不动点检验")
    return y


class Balance(Splice):
    def _from(self, b):
        if b < cnf.left((1, 0)):
            return super()._from(b)
        p = Point.at(cnf.bt_height(b, check=False))
        if b <= append(p.b):
            return self.before.from_BT(b, check=False)
        t, y = top(p.levels)
        if b > t:
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("BT 参数尚无算法 " + show_bt(b))
        if b == t:
            return y
        cols, roles, i = cut(p.b, b)
        word = read_columns(p.y, *balance(cols, roles), self._from)
        if i == len(b):
            return word
        return self._local(Point(p.levels, word, b[:i])).to(b)

    def _to(self, y):
        if y < (1, 3, 9):
            return super()._to(y)
        levels = cnf.height(y)
        if y <= self.before.zone(levels).end:
            return self.before.to_BT(y, check=False)
        b, v = top(levels)
        if y > v:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("Y 参数尚无算法 " + plain_y.show_y(y))
        if y == v:
            return b
        return bridge._locate(b, y, bt_step, self._from)


def test():
    c = Balance()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert c.from_BT(b) == y and c.to_BT(y) == b
        base = ty.strong(p.y) + MARK + (6,)
        for j in range(8):
            t = bt_step(b, j)
            v = c.from_BT(t)
            if j >= 2:
                raw = base + tuple(2 + (1 << k) for k in range(3, j + 2))
                assert v == ny.normalize(raw)
                assert raw == wy.step(base + (11,), j - 1, check=False)
            assert c.to_BT(v) == t
            for h in range(3):
                z = bt_step(t, h)
                assert c.to_BT(c.from_BT(z)) == z


if __name__ == "__main__":
    test()
