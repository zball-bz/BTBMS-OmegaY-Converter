"""复合低行上多笔有限指数的候选，见 shared_series.md。"""

from __future__ import annotations

from full import embedding
from full import weak_y as wy
from full.fan import Inconsistent
from low import plain_y as py
from low.native_bt import bt_step, parse_bt

from . import query_price as qp
from .canonical_scope import implant
from .ladder import Projection, _ends

Y_TOP = (1, 3, 8, 9, 2, 5, 13, 21, 22)
B_TOP = parse_bt("(0)(1^(2,1),1^(2)(3))")
Y_OPEN = (1, 3, 8, 9, 2, 5, 13, 21, 23)
B_OPEN = parse_bt("(0)(1^(2,1),1^(2,1))")


def _need(ok, msg):
    if not ok:
        raise Inconsistent(msg)


class Series(Projection):
    """先把高事件改成直付，再按真实共享关系重建满连与供价森林。"""

    def __init__(self, y, *, check=True):
        y = tuple(y)
        if y >= Y_OPEN:
            raise ValueError("超过当前受保护共享行范围")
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
        unit = (((self.N, ()),),)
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
            private_word = []
            while (
                k < self.N
                and actual.get(k) == q
                and self.parents[k] == (x,) + self.parents[x][1:]
            ):
                t = self.end[k]
                _need(
                    all(
                        p > k or (p == k and r == 0)
                        for j in range(k + 1, t)
                        for r, p in enumerate(self.parents[j])
                    ),
                    "共享副列的子树仍需早名",
                )
                self.private.update(range(k, t))
                private_word.extend(v - y[k] + 1 for v in y[k:t])
                k = t
            if all(v == 1 for v in private_word):
                self.prices[x] = unit * (len(private_word) + 1)
            else:
                other = type(self)(tuple(private_word), check=False)
                price = qp.normalize(other.raw())
                self.prices[x] = implant(price, self.N)
            self.after[x] = k
        self.main.difference_update(self.private)
        self._links()

    def _links(self):
        self.payload = {}
        self.links = {}
        self.hidden = set(self.private)
        for x in reversed(range(self.N)):
            if x in self.private:
                continue
            s = self.mark[x]
            if s < 0:
                continue
            z = self.after.get(x, x + 1)
            if z < self.N and self.mark[z] == s:
                if x in self.shared:
                    if (
                        z not in self.shared
                        and self.parents[z] == (x,) + self.parents[x][1:]
                    ):
                        self.links[x] = z
                elif self.parents[z] == (x,) * (len(self.parents[x]) + 1):
                    self.links[x] = z
            if x in self.shared:
                charge = ((self.shared[x], self.prices[x]),)
            else:
                charge = ((s, ()),)
            if x in self.links:
                if z in self.shared:
                    charge = ((s, self.prices[z]),) + self.payload[z][1:]
                else:
                    charge += self.payload[z]
            self.payload[x] = charge
        targets = set(self.links.values())
        live = self.N
        for x in reversed(range(self.N)):
            if x in self.private:
                continue
            if x in targets and self.end[x] <= live:
                self.hidden.add(x)
            else:
                live = x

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
            return self.prices[a]
        if x + 1 >= self.until[a]:
            return ()
        if self.shared.get(x + 1) == q:
            if self.end[x + 1] == self.after[x + 1] and x + 1 not in self.links:
                self.hidden.add(x + 1)
            return self.prices[x + 1]
        return self.prices[a]

    def column(self, x, skip=0):
        v = super().column(x, skip)
        if x not in self.payload:
            return v
        s = self.mark[x]
        n = self.width[x]
        if v[-n:] != ((s, ()),) * n:
            _need(
                x not in self.shared and x not in self.holder,
                "共享高点缺少应有的满额结余",
            )
            return v
        c = v[:-n]
        for p, h in self.payload[x]:
            while c and c[-1][0] == p and c[-1][1] < h:
                c = c[:-1]
            c += ((p, h),)
        return c


def predict(y, *, check=True, verify=False):
    y = tuple(y)
    if y == Y_OPEN:
        return B_OPEN
    t = qp.normalize(Series(y, check=check).raw(), verify=verify)
    if check and not embedding.bt_standard(t):
        raise Inconsistent("候选像未通过真实标准性检查")
    return t


def invert(t, *, check=True):
    from full.normal_y import normalize

    from .reverse_open import compile_bt

    y = normalize(compile_bt(t, check=check))
    if check:
        _need(predict(y) == t, "标准化以后未能回读原来的父式")
    return y


def verify_family(r, n):
    """r≥2 的有限指数端点和 n≥1 的正支。"""
    from full.normal_y import normalize

    from .reverse_open import compile_bt

    _need(type(r) is int and type(n) is int and r >= 2 and n >= 1, "需要 r≥2、n≥1")
    y = Y_TOP[:-2] + (21,) * (r - 1)
    t = bt_step(B_TOP, r - 1)
    _need(wy.step(Y_TOP, r - 2) == y and predict(y) == t, "有限端点的候选正向不符")
    _need(invert(t) == y, "有限端点的候选反向不符")
    lower = wy.step(y, n)
    upper = bt_step(t, n + 1)
    _need(predict(lower) == upper, "有限端点的正支投影不符")
    x = (1, 2, 4, 9, 22) + (35,) * (r - 1)
    raw = compile_bt(upper)
    _need(raw == wy.step(x, n, check=False), "正支的逆编译未给出预期的 Y 原支")
    _need(normalize(raw) == lower, "正支的原生标准代表不符")
    return lower, upper


def verify_open(n):
    """第二枚 K 的正支与原生 BT 相邻上下界。包括第零份。"""
    from full.normal_y import normalize

    from .reverse_open import compile_bt

    _need(type(n) is int and n >= 0, "需要自然数下标")
    y = wy.step(Y_OPEN, n)
    t = predict(y)
    a = bt_step(B_TOP, 1)
    for _ in range(n):
        a = ((), ((0, (((1, ()), (0, ())),)), (0, implant(a, 1))))
    _need(t == a, "内部递推不符")
    _need(bt_step(B_OPEN, n) < t < bt_step(B_OPEN, n + 1), "不在相邻两支之间")
    pre = compile_bt(t)
    _need(
        pre == wy.step((1, 2, 4, 9, 22, 35, 37), n, check=False), "编译所得原生支不符"
    )
    _need(normalize(pre) == y, "原生标准化未回到输入")
    return y, t
