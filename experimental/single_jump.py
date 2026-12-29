"""到 (1,3,9) 的统一单高标候选。见 single_jump.md。"""

from __future__ import annotations

from full import embedding as emb
from full import weak_y as wy
from full.fan import BudgetExceeded, Inconsistent
from low.native_bt import bt_step, parse_bt

from .ladder import Projection, _ends
from .self_rows import cap, normalize, scope

Y_TOP = (1, 3, 9)
B_TOP = parse_bt("(0)(1^(2,2),1)")


def _need(ok, msg):
    if not ok:
        raise Inconsistent(msg)


class Uniform(Projection):
    """同一套主副列规则用于每一个实际高父。"""

    def __init__(self, y, check=True):
        self.y = tuple(y)
        self.N = len(y)
        self.end = _ends(y, True)
        self.until = _ends(y, False)
        self.parents = []
        self.mark = []
        self.post = []
        self.orig = []
        self.names = []
        self.cover = [{} for _ in y]
        self.main = set()
        self.rates = {}
        self.busy = set()
        for i, r in enumerate(wy.rows(y, check=check)):
            a = []
            names = []
            s = -1
            q = -1
            post = []
            for h, u in r:
                if s >= 0:
                    _need(wy.degree(h) == 0, "超出单高标范围")
                    post.append(u)
                    continue
                if wy.degree(h) == 0:
                    a.append(u)
                    names.append(wy.root(h))
                else:
                    _need(len(h) == 2 and wy.degree(h) == 1, "超出单高标范围")
                    s = wy.root(h)
                    q = u
            self.parents.append(tuple(a))
            self.post.append(tuple(post))
            self.names.append(tuple(names))
            self.mark.append(q)
            self.orig.append(s)
            if q >= 0 and a[0] == q:
                _need(
                    all(j == q for j in a) and len(a) == len(self.parents[q]) + 1,
                    "高标主列没有满接上父",
                )
                self.main.add(i)
                for j in range(i, self.end[i]):
                    self.cover[j][q] = i
        # 未越过高事件时，主列借费的阈值以恰到高事件为准。
        # 只去掉后段质量，保留原主列数字以确定底子树。
        postmass = []
        for x, v in enumerate(self.post):
            if not v:
                postmass.append((1,))
                continue
            t = [1] * (len(v) + 1)
            for r in reversed(range(len(v))):
                t[r] = t[r + 1] + postmass[v[r]][r]
            postmass.append(tuple(t))
            if x in self.main:
                base = y[x] - t[0] + 1
                self.until[x] = next(
                    (j for j in range(x + 1, self.N) if y[j] < base), self.N
                )
        self.after = {}
        self.full = set()
        self.selfprice = set()
        for i in self.main:
            q = self.mark[i]
            stop = self.end[i]
            z = i + 1
            sat = False
            iso = False
            if (
                self.post[i]
                or z < stop
                and (
                    (self.mark[z] == q and self.parents[z][-1] != q)
                    or self.parents[z][1:2] == (i,)
                    or self.active(z, 0)
                )
            ):
                sat = True
            else:
                while (
                    z < stop
                    and self.mark[z] == q
                    and self.parents[z][0] == i
                    and self.parents[z][-1] == q
                ):
                    k = z + 1
                    t = self.end[z]
                    if (
                        self.post[z]
                        or self.parents[z][1:2] != (q,)
                        or self.active(z, 0)
                    ):
                        sat = True
                        break
                    if iso:
                        sat = True
                        if k == t:
                            z = t
                        break
                    if k < t and len(self.parents[k]) > 1:
                        b = self.parents[k][1]
                        over = (
                            len(self.parents[k]) > 2
                            or self.mark[k] >= 0
                            or self.active(k, 1)
                            or k + 1 < t
                        )
                        if b > q or (b == q and over):
                            sat = True
                            break
                        if b == q and z == i + 1:
                            iso = True
                    z = t
            self.after[i] = z
            if sat:
                self.full.add(i)
            if sat or iso:
                self.selfprice.add(i)
        self.links = {}
        self.direct = set()
        self.extra = {}
        self.hidden = set()
        for x in range(self.N):
            if self.mark[x] < 0:
                continue
            z = self.after.get(x, x + 1)
            if z >= self.N or self.orig[z] != self.orig[x]:
                continue
            if self.post[x]:
                continue
            if self.post[z] and self.mark[z] == x:
                _need(
                    self.parents[z] == (x,) * (len(self.parents[x]) + 1)
                    and self.post[z] == (x,),
                    "第一条高后行没有满接上父",
                )
                self.direct.add(x)
                continue
            if self.parents[z] == (x,) * (len(self.parents[x]) + 1):
                self.links[x] = z
            elif (
                x in self.main
                and x not in self.full
                and self.mark[z] < self.mark[x]
                and self.parents[z] == (x,) + self.parents[x][1:]
            ):
                self.links[x] = z
        # 连线深处也可能引用当前载点。这时只把自名送过来，
        # 必须保留后点以解释未送过来的实际后文。
        # 带后行的实际 Δ 不经过低行的 K 截断。只记尚未截掉的真实尾段。
        self.intrinsic = [1 + len(v) if v else 0 for v in self.post]
        self.protected = {
            i
            for i in self.selfprice
            if not self.post[i]
            and self.mark[i] != self.orig[i]
            and (i in self.links or i in self.full)
        }
        targets = set(self.links.values())
        while True:
            self.hidden.clear()
            live = [self.N] * (self.N + 1)
            for i in reversed(range(self.N)):
                follow = live[self.after.get(i, i + 1)]
                if i in targets and self.end[i] <= follow and i not in self.protected:
                    self.hidden.add(i)
                    live[i] = follow
                else:
                    live[i] = i
            self.live = live
            self.extra.clear()
            self.rates.clear()
            count = len(self.protected)
            for i in reversed(self.links):
                self.payload(i)
            if count == len(self.protected):
                break

    def folded_leaf(self, x):
        return self.end[x] <= self.live[self.after.get(x, x + 1)]

    def payload(self, x):
        if x in self.extra:
            return self.extra[x]
        q = self.mark[x]
        i = self.cover[x][q]
        if self.post[x] or x in self.direct:
            return ((q, cap(self.N)),) + tuple((p, ()) for p in self.post[x])
        out = ((q, ()),) if i in self.full else ()
        if x in self.links:
            z = self.links[x]
            if self.mark[z] == x:
                out = ((q, self.rate(z)[0]),) + self.payload(z)
            else:
                out += self.payload(z)
            self.intrinsic[x] = self.intrinsic[z]
            if self.parents[z][1:2] == (x,):
                bound = self.K(x)
                for k, (r, h) in enumerate(out[: len(out) - self.intrinsic[z]]):
                    if h >= bound:
                        if h > bound or k + 1 < len(out):
                            self.protected.add(z)
                        self.intrinsic[x] = 0
                        out = out[:k] + ((r, cap(self.N)),)
                        break
        self.extra[x] = out
        return out

    def column(self, x, skip=0):
        slots = []

        def pay(a, h):
            while slots and slots[-1][0] == a and slots[-1][1] < h:
                slots.pop()
            slots.append((a, h))

        for r in range(skip, len(self.parents[x])):
            pay(self.parents[x][r], self.price(x, r))
        if self.mark[x] >= 0:
            q = self.mark[x]
            if self.cover[x][q] in self.busy:
                pay(q, ())
            else:
                for a, h in self.payload(x):
                    pay(a, h)
        return tuple(slots)

    def rate(self, i):
        H, full, end = super().rate(i)
        _need(
            full == (i in self.full)
            and end == self.after[i]
            and (H == self.K(self.mark[i])) == (i in self.selfprice),
            "预判与实际主价不同",
        )
        return H, full, end

    def _fold(self, i):
        a = self.mark[i]
        j, stop = i + 1, self.end[i]
        if (
            self.post[i]
            or j < stop
            and (
                (self.mark[j] == a and self.parents[j][-1] != a)
                or self.parents[j][1:2] == (i,)
                or self.active(j, 0)
            )
        ):
            return self.K(a), True, j
        body = []
        positive = False
        while (
            j < stop
            and self.mark[j] == a
            and self.parents[j][0] == i
            and self.parents[j][-1] == a
        ):
            k, t = j + 1, self.end[j]
            if self.post[j] or self.parents[j][1:2] != (a,) or self.active(j, 0):
                return self.K(a), True, j
            if body and body[0] == self.K(a)[0]:
                return self.K(a), True, t if k == t else j
            positive |= k < t
            if k < t and len(self.parents[k]) > 1:
                q = self.parents[k][1]
                over = (
                    len(self.parents[k]) > 2
                    or self.mark[k] >= 0
                    or self.active(k, 1)
                    or k + 1 < t
                )
                if q > a or (q == a and over):
                    return self.K(a), True, j
                charge = ((q, ()),) if q == a else self.column(k, skip=1)
                head = ((self.N, ()),) + self._attach(
                    charge, self.N + 1 + len(body), {}
                )
                tail = self.emit(j, t, offset=len(body), omit=self.folded_leaf(k))
                body.append(head)
                body.extend(tail[1:])
            else:
                body.extend(self.emit(j, t, offset=len(body)))
            j = t
        if not positive:
            body.append(((self.N, ()),))
        h = scope(tuple(body), self.N)
        return h, False, j


def predict(y, *, check=True):
    y = tuple(y)
    if y > Y_TOP:
        raise ValueError("超出单高标候选范围")
    if y == Y_TOP:
        return B_TOP
    t = normalize(Uniform(y, check=check).raw())
    if check and not emb.bt_standard(t):
        raise Inconsistent("候选像不是原生标准式")
    return t


def verify_branch(n):
    _need(type(n) is int and n >= 1, "需取正整数份")
    u = wy.step(Y_TOP, n)
    t = predict(u)
    _need(bt_step(B_TOP, n - 1) < t < bt_step(B_TOP, n), "没有落在预期相邻支间")
    return u, t


def _digits(b, predict, Y_TOP, B_TOP, budget):
    """逐位二分的候选逆。入口会核对 BT，返回前重算正向。"""
    if b > B_TOP or not emb.bt_standard(b):
        raise ValueError("需要候选区间内的标准 BT 项")
    top = ()
    calls = 0
    while True:

        def below(v):
            nonlocal calls
            if budget is not None and calls >= budget:
                raise BudgetExceeded("已到逐位反查预算，本次没有结论")
            calls += 1
            t = top + (v,)
            if t > Y_TOP or not wy.standard(t):
                return False
            return predict(t, check=False) <= b

        if predict(top, check=False) == b:
            return top
        lo, hi = 0, 1
        while below(hi):
            lo, hi = hi, 2 * hi
        while hi - lo > 1:
            mid = (hi + lo) // 2
            if below(mid):
                lo = mid
            else:
                hi = mid
        if not lo:
            raise Inconsistent("逐位查找未遇到目标")
        top += (lo,)


def invert_digits(b, *, budget=None):
    """逐位二分的候选逆。"""
    return _digits(b, predict, Y_TOP, B_TOP, budget)


def invert(b, *, check=True):
    """先逆编译成原始词，再在 Y 内标准化。不预设所求标准词的长度。"""
    from full.normal_y import normalize as standard

    from .reverse_open import compile_bt

    if b > B_TOP:
        raise ValueError("超出单高标末事件范围")
    y = standard(compile_bt(b, check=check))
    if check and predict(y) != b:
        raise Inconsistent("标准化以后未能回读输入父表")
    return y
