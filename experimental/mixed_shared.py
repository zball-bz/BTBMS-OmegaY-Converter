"""共享副列的混合孩子和外名。候选，见 mixed_shared.md。"""

from __future__ import annotations

from full import embedding
from full import weak_y as wy
from full.fan import Inconsistent
from low import plain_y as py
from low.native_bt import bt_step, parse_bt

from . import query_price as qp
from .canonical_scope import fields, scope
from .ladder import Projection, _ends

Y_BASE = (1, 3, 8, 9, 2, 5, 13, 21, 23)
_STEM = Y_BASE + (4, 9, 22, 35, 38)
Y_ONE = _STEM + (34,)
Y_TWO = Y_ONE + (61,)
Y_END = _STEM + (35,)
Y_TOP = Y_BASE[:-1] + (24,)
Y_SELF = Y_BASE[:-1] + (25,)
B_SELF = parse_bt("(0)(1^(2,2))")
B_ONE = parse_bt("(0)(1^(2,1),1^(2,1),1)")
B_TWO = parse_bt("(0)(1^(2,1),1^(2,1),1,1)")
B_END = parse_bt("(0)(1^(2,1)(2))")
B_TOP = parse_bt("(0)(1^(2,1^(3,1),1))")


def _need(ok, msg):
    if not ok:
        raise Inconsistent(msg)


class Mixed(Projection):
    """先把高事件改成直付，再按真实共享关系重建满连与供价森林。"""

    limit = Y_SELF

    def __init__(self, y, *, check=True):
        y = tuple(y)
        if y >= self.limit:
            raise ValueError("超过当前混合共享行范围")
        profile = []
        self.holder = {}
        actual = {}
        for i, row in enumerate(wy.rows(y, check=check)):
            ordinary = []
            high = False
            for h, q in row:
                _need(not high, "标记必须唯一且在顶端")
                if wy.degree(h) == 0:
                    ordinary.append(q)
                else:
                    _need(wy.degree(h) == 1 and len(h) == 2, "新出现了更高事件")
                    p = wy.root(h)
                    high = True
                    if q != p:
                        actual[i] = q
                        self.holder[q] = p
            profile.append((tuple(ordinary), high))
        shadow = py.decode(profile)
        super().__init__(shadow, check=False)
        _need(self.parents == [v[0] for v in profile], "改成直付改变了普通父")
        self.y = y
        self.shadow = shadow
        self.end = _ends(y, True)
        self.until = _ends(y, False)
        self.shared = {}
        self.private = set()
        self.prices = {}
        self.after = {}
        self.working = set()
        for x, q in actual.items():
            if x in self.private:
                continue
            _need(
                q not in actual and self.mark[q] == self.mark[x] == self.holder[q],
                "共享上父层级不合格",
            )
            _need(
                self.parents[x] == (q,) * (len(self.parents[q]) + 1), "不是全满共享点"
            )
            self.shared[x] = q
            for j in range(x, self.end[x]):
                self.cover[j][q] = x
            k = x + 1
            while (
                k < self.N
                and actual.get(k) == q
                and self.parents[k] == (x,) + self.parents[x][1:]
            ):
                # 只标出树根，以便内部的其它共享点仍在自己的层级求价。
                self.private.add(k)
                k = self.end[k]
            self.after[x] = k
        self._chains()

    def _chains(self):
        self.extras = {}
        self.links = {}
        self.hidden = set()
        for x in reversed(range(self.N)):
            if x in self.private or self.mark[x] < 0:
                continue
            z = self.after.get(x, x + 1)
            if z >= self.N or self.mark[z] != self.mark[x]:
                continue
            if x in self.shared:
                if (
                    z not in self.shared
                    and self.parents[z] == (x,) + self.parents[x][1:]
                ):
                    self.links[x] = z
            elif self.parents[z] == (x,) * (len(self.parents[x]) + 1):
                self.links[x] = z
        targets = set(self.links.values())
        self.live = [self.N] * (self.N + 1)
        for x in reversed(range(self.N)):
            following = self.live[self.after.get(x, x + 1)]
            if x in targets and self.end[x] <= following:
                self.hidden.add(x)
                self.live[x] = following
            else:
                self.live[x] = x

    def folded_leaf(self, x):
        return self.end[x] <= self.live[self.after.get(x, x + 1)]

    def shared_price(self, x):
        if x in self.prices:
            return self.prices[x]
        _need(x not in self.working, "共享价形成循环")
        self.working.add(x)
        body = []
        positive = False
        z = x + 1
        p = self.mark[x]
        while z < self.after[x]:
            t = self.end[z]
            k = z + 1
            if k == t:
                body.append(((self.N, ()),))
            else:
                positive = True
                if len(self.parents[k]) > 1:
                    _need(self.parents[k][1] <= p, "共享混合孩子的第二父越过高根")
                    charge = self.column(k, skip=1)
                    head = ((self.N, ()),) + self._attach(
                        charge, self.N + 1 + len(body), {}
                    )
                    tail = self.emit(z, t, offset=len(body), omit=self.folded_leaf(k))
                    body.append(head)
                    body.extend(tail[1:])
                else:
                    body.extend(self.emit(z, t, offset=len(body)))
            z = t
        if not positive:
            body.append(((self.N, ()),))
        h = scope(tuple(body), self.N)
        _need(all(a <= p or a >= self.N for a in fields(h)), "共享价含未开放的早名")
        self.prices[x] = h
        self.working.remove(x)
        return h

    def _payload(self, x):
        pending = []
        j = x
        while j not in self.extras:
            pending.append(j)
            if j not in self.links:
                break
            j = self.links[j]
        for j in reversed(pending):
            p = self.mark[j]
            if j in self.shared:
                charge = ((self.shared[j], self.shared_price(j)),)
            else:
                charge = ((p, ()),)
            if j in self.links:
                z = self.links[j]
                if z in self.shared:
                    charge = ((p, self.shared_price(z)),) + self.extras[z][1:]
                else:
                    charge += self.extras[z]
            self.extras[j] = charge
        return self.extras[x]

    def price(self, x, r):
        q = self.names[x][r]
        if q not in self.holder:
            return super().price(x, r)
        if self.shared.get(x) == q:
            return ()
        g = self.cover[x].get(q)
        if g is None:
            return ()
        if r + 1 < len(self.parents[x]) or self.mark[x] >= 0:
            return self.shared_price(g)
        if x + 1 >= self.until[g]:
            return ()
        if self.shared.get(x + 1) == q:
            if self.end[x + 1] == self.after[x + 1] and x + 1 not in self.links:
                self.hidden.add(x + 1)
            return self.shared_price(x + 1)
        return self.shared_price(g)

    def column(self, x, skip=0):
        v = super().column(x, skip)
        p = self.mark[x]
        if p < 0 or x in self.private:
            return v
        n = self.width[x]
        if v[-n:] != ((p, ()),) * n:
            _need(x not in self.shared and x not in self.holder, "共享高点缺少满额结余")
            return v
        c = v[:-n]
        for a, h in self._payload(x):
            while c and c[-1][0] == a and c[-1][1] < h:
                c = c[:-1]
            c += ((a, h),)
        return c

    def emit(self, start, stop, *, offset=None, omit=False):
        inside = offset is not None
        keep = []
        x = start
        while x < stop:
            keep.append(x)
            if inside and x == start:
                x += 1
            elif x in self.main:
                x = self.rate(x)[2]
            else:
                x = self.after.get(x, x + 1)
        _need(x == stop, "私段越过了本层")
        out = []
        positions = {}
        for i in keep:
            if i in self.hidden or (omit and i == start + 1):
                continue
            host = (self.N + 1 + offset if inside else 0) + len(out)
            positions[i] = host
            if inside and i == start:
                out.append(((self.N, ()),))
            else:
                col = self.column(i)
                _need(
                    inside or all(q in positions for q, _ in col), "消隐点仍被后列引用"
                )
                out.append(self._attach(col, host, positions))
        return tuple(out)


def predict(y, *, check=True, verify=False):
    if tuple(y) == Y_SELF:
        return B_SELF
    t = qp.normalize(Mixed(tuple(y), check=check).raw(), verify=verify)
    if check and not embedding.bt_standard(t):
        raise Inconsistent("候选像未通过真实标准性")
    return t


def invert(t, *, check=True):
    from full.normal_y import normalize

    from .reverse_open import compile_bt

    y = normalize(compile_bt(t, check=check))
    if check:
        _need(predict(y) == t, "标准化以后未能回读原来的父式")
    return y


def verify_branch(n):
    """四个端点和各自的第 n 支。"""
    _need(type(n) is int and n >= 0, "需要自然数下标")
    out = []
    for y, t, c in [
        (Y_ONE, B_ONE, 1),
        (Y_TWO, B_TWO, None),
        (Y_END, B_END, 1),
        (Y_TOP, B_TOP, 0),
    ]:
        _need(predict(y) == t and invert(t) == y, "端点未能往返")
        z = wy.step(y, n)
        b = predict(z)
        if c is None:
            _need(b == bt_step(t, n + 1), "满连正支与预期不符")
        else:
            _need(bt_step(t, n + c) < b < bt_step(t, n + c + 1), "未落在相邻界内")
        _need(invert(b) == z, "分支未能往返")
        out.append((z, b))
    return tuple(out)
