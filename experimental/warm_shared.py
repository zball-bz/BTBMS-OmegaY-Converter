"""允许共享高点具有只从底行进入的后裔。候选区间见 warm_shared.md。"""

from __future__ import annotations

from full import embedding
from full import weak_y as wy
from full.fan import Inconsistent
from low import plain_y as py
from low.native_bt import parse_bt

from . import query_price as qp
from .ladder import Projection, _ends

Y_TOP = (1, 3, 8, 9, 2, 5, 13, 20)
B_TOP = parse_bt("(0)(1^(2,1),1^(2),1)")


def _need(ok, message):
    if not ok:
        raise Inconsistent(message)


class LowChildren(Projection):
    """把高事件改为直付后重新计算整棵树，再还原共享行的价格。"""

    def __init__(self, y, *, check=True):
        y = tuple(y)
        if y >= Y_TOP:
            raise ValueError("超出本层的共享行范围")
        profile = []
        self.holder = {}
        self.shared = {}
        for i, row in enumerate(wy.rows(y, check=check)):
            parents = []
            high = False
            for h, q in row:
                _need(not high, "高事件必须唯一且在顶端")
                if wy.degree(h) == 0:
                    parents.append(q)
                else:
                    a = wy.root(h)
                    _need(wy.degree(h) == 1 and len(h) == 2, "出现新的高行形状")
                    high = True
                    if a != q:
                        self.shared[i] = q
                        self.holder[q] = a
            profile.append((tuple(parents), high))
        shadow = py.decode(profile)
        super().__init__(shadow, check=False)
        _need(self.parents == [v[0] for v in profile], "降为直付改变普通父向量")
        self.shadow = shadow
        self.y = y
        self.end = _ends(y, True)
        self.until = _ends(y, False)
        self.unit = (((self.N, ()),),)
        for i, q in self.shared.items():
            _need(
                q not in self.shared and self.mark[q] == self.mark[i] == self.holder[q],
                "共享上父的层级不合格",
            )
            _need(
                self.parents[i] == (q,) * (len(self.parents[q]) + 1),
                "共享点并非全满直接孩子",
            )
            _need(
                i + 1 == self.end[i] or self.parents[i + 1][1:2] != (i,),
                "共享点有强孩子",
            )
            for j in range(i, self.end[i]):
                self.cover[j][q] = i

    def price(self, x, r):
        q = self.names[x][r]
        if q not in self.holder:
            return super().price(x, r)
        if self.shared.get(x) == q:
            return ()
        a = self.cover[x].get(q)
        if a is None:
            return ()
        if r + 1 < len(self.parents[x]) or self.mark[x] >= 0:
            return self.unit
        if x + 1 >= self.until[a]:
            return ()
        if self.shared.get(x + 1) == q and self.end[x + 1] == x + 2:
            self.hidden.add(x + 1)
        return self.unit

    def column(self, x, skip=0):
        v = super().column(x, skip)
        if x not in self.holder and x not in self.shared:
            return v
        p = self.mark[x]
        n = self.width[x]
        _need(v[-n:] == ((p, ()),) * n, "共享点缺少预期的饱和结余")
        c = v[:-n]
        q = self.holder.get(x, self.shared.get(x))
        while c and c[-1][0] == q and c[-1][1] < self.unit:
            c = c[:-1]
        return c + ((q, self.unit),)


def predict(y, *, check=True, verify=False):
    """先验证标准域，再作候选投影。此检查不能充当对应定理。"""
    y = tuple(y)
    if y == Y_TOP:
        return B_TOP
    t = qp.normalize(LowChildren(y, check=check).raw(), verify=verify)
    if check and not embedding.bt_standard(t):
        raise Inconsistent("候选像未通过原生标准性")
    return t


def invert(t, *, check=True):
    """先编译原始词，再用真正的 ω-Y 标准化，默认核对候选正向回读。"""
    from full.normal_y import normalize

    from .reverse_open import compile_bt

    y = normalize(compile_bt(t, check=check))
    if check:
        _need(y <= Y_TOP and predict(y) == t, "标准化以后未通过本段候选回读")
    return y


def _row(p, root, x):
    return ((p, (((x, ()), (root, ())),)), (p, (((x, ()),),)))


def _formula(n):
    t = [(), _row(0, 0, 1), _row(1, 0, 2), ((2, ()),), ((0, ()),)]
    for i in range(n + 1):
        p = 4 + 3 * i
        t.append(_row(p, p, p + 1))
        if i < n:
            t.append(_row(p + 1, p, p + 2))
            t.append(((p + 2, ()),) + _row(p + 1, p, p + 3))
    return tuple(t)


def verify_branch(n):
    """复算 n≥1 时候选表两条分支公式。"""
    from full.normal_y import normalize
    from low.native_bt import bt_step

    from .reverse_open import compile_bt

    _need(type(n) is int and n >= 1, "需要正整数下标")
    y = wy.step(Y_TOP, n)
    t = bt_step(B_TOP, n + 1)
    raw = LowChildren(y).raw()
    _need(raw == _formula(n), "原生支与显式父表式不符")
    _need(qp.normalize(raw) == t, "水平代表与下一支不符")
    pre = compile_bt(t)
    _need(
        pre == wy.step((1, 2, 4, 9, 22, 34), n, check=False),
        "逆编译未给出预期的 Y 分支",
    )
    _need(normalize(pre) == y, "逆编译的标准词不符")
    return y, t
