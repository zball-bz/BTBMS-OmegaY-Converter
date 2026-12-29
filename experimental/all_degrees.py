"""无次数上限的正向试验。存在已知反例，只用于搜索和核对。

基本读法见 multi_jump.md。额外列、反例和检查条件见 all_degrees.md。
用 supplement=False 可独立重放不加额外列的版本。
"""

from __future__ import annotations

from full import embedding as emb
from full import weak_y as w
from full.fan import BudgetExceeded, Inconsistent
from low.native_bt import show_bt

from .canonical_scope import remap
from .ladder import _ends
from .self_rows import cap, normalize, scope
from .single_jump import Uniform


def need(x, v):
    if not x:
        raise Inconsistent(v)


def prev(h, q):
    d = w.degree(h)
    if w.root(h) == q:
        return h[:-2] + ((0, q, d - 1), w.END)
    return w.extend(h, q, d - 1)


def load(h, level, x):
    return cap(x) * level + remap(h, lambda p: p + level if p > x else p)


class Projection(Uniform):
    """以实地址登记主价。额外列只参与输出，后来的名字仍指向主列。"""

    def __init__(self, y, check=True, *, supplement=True, max_columns=4096):
        if max_columns is not None and (
            type(max_columns) is not int or max_columns < 1
        ):
            raise ValueError("输出列数上限应为正整数或 None")
        self.supplement = supplement
        self.max_columns = max_columns
        self.y = tuple(y)
        self.N = N = len(y)
        self.end = _ends(y, True)
        self.until = _ends(y, False)
        self.parents = []
        self.names = []
        self.orig = []
        self.mark = []
        self.main = set()
        self.rates = {}
        self.busy = set()
        self.cover = [{} for i in y]
        A, P = w._unpack(y, check)
        self.P = P
        self.capped = {}
        self.widths = {}
        self.pre_cache = {}
        self.A = A
        rows = self.rows = w.rows(y, check=False)
        self.threshold = {}
        self.ord = []
        # 同一个记录内可有任意多个不同次数的高事件。
        for i, row in enumerate(rows):
            t = len(row)
            if t and w.degree(row[-1][0]):
                t -= 1
                h, q = row[-1]
                self.mark.append(q)
                self.orig.append(h)
                self.ord.append(w.degree(h))
            else:
                self.mark.append(-1)
                self.orig.append(())
                self.ord.append(0)
            self.parents.append(tuple(q for h, q in row[:t]))
            self.names.append(tuple(h for h, q in row[:t]))
            for k, (h, q) in enumerate(row):
                d = w.degree(h)
                if d and q == row[0][1]:
                    if k == t:
                        self.main.add(i)
                    name = prev(h, q)
                    need(
                        k and row[k - 1][0] == name, ("高事件没有紧前行", i, name, row)
                    )
                    self.threshold[i, name] = w._save(
                        P[:i], tuple(min(g, P[a].floor(h)) for a, g in enumerate(A[i]))
                    )
                    for j in range(i, self.end[i]):
                        self.cover[j][name] = (i, k == t)
        # 找出可以装入附高的私段；价格等于 K 与实际饱和须分别记。
        self.after = {}
        self.full = set()
        self.selfprice = set()
        for i in self.main:
            q = self.mark[i]
            stop = self.end[i]
            z = i + 1
            sat = False
            iso = False
            if z < stop and (
                self.same(i, z)
                and self.parents[z][-1] != q
                or self.parents[z][1:2] == (i,)
                or self.active(z, 0)
            ):
                sat = True
            else:
                while (
                    z < stop
                    and self.same(i, z)
                    and self.parents[z][0] == i
                    and self.parents[z][-1] == q
                ):
                    k = z + 1
                    t = self.end[z]
                    if self.parents[z][1:2] != (q,) or self.active(z, 0):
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
                        if b > q or b == q and over:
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
        self.passive = {}
        self.intrinsic = [0] * N
        self.linked_degree = {}
        self.excess = {}
        self.links = {}
        self.high = {}
        self.extra = {}
        self.hidden = set()
        # 先判断末标本身是否已由更高事件定价，再决定能否转交。
        self.paid = set()
        for x in range(N):
            if self.mark[x] < 0:
                continue
            if self.active(x, len(self.rows[x]) - 1):
                key = self.orig[x]
                if (
                    (self.cover[x][key][1] and self.cover[x][key][0] not in self.full)
                    or x + 1 < self.end[self.cover[x][key][0]]
                    or x + 1 in self.full
                    or not self.cover[x + 1].get(key, (None, True))[1]
                ):
                    self.paid.add(x)
        for x in range(N):
            if self.mark[x] < 0 or x in self.paid:
                continue
            z = self.after.get(x, x + 1)
            if z >= N:
                continue
            g = self.orig[x]
            if A[z][x] > g:
                self.high[x] = z
                continue
            a = A[z][x]
            if (
                a
                and w.root(a) == x
                and a[:-2] == g[:-1]
                and w.degree(a) > 0
                and a == self.orig[z]
            ):
                self.links[x] = z
                self.linked_degree[x] = w.degree(a)
                continue
            m = next((k for k, (h, p) in enumerate(rows[z]) if h >= g), None)
            if m is None:
                continue
            q = rows[z][m][1]
            pre = tuple(r for h, r in rows[z][:m])
            regular = all(p == x for p in pre) and A[z][x] >= w.extend(g, x, 0)
            if regular and q < x:
                self.excess[x] = w.degree(A[z][x])
            back = (
                x in self.main
                and x not in self.full
                and q < self.mark[x]
                and pre == (x,) + self.parents[x][1:]
            )
            if not (regular or back):
                continue
            if rows[z][m][0] != g or m + 1 < len(rows[z]) or z in self.paid:
                if q < x:
                    self.links[x] = z
                    self.passive[x] = m
            else:
                self.links[x] = z
        self.protected = {
            i
            for i in self.selfprice
            if self.mark[i] != w.root(self.orig[i])
            and (i in self.links or i in self.full)
        }
        targets = set(self.links.values())
        for passes in range(N + 2):
            self.hidden.clear()
            live = [N] * (N + 1)
            for i in range(N - 1, -1, -1):
                follow = live[self.after.get(i, i + 1)]
                if i in targets and self.end[i] <= follow and i not in self.protected:
                    self.hidden.add(i)
                    live[i] = follow
                else:
                    live[i] = i
            self.live = live
            self.extra.clear()
            self.rates.clear()
            cnt = len(self.protected)
            for i in range(N - 1, -1, -1):
                if i in self.links or i in self.high:
                    self.payload(i)
            if len(self.protected) == cnt:
                break

    def same(self, i, z):
        return self.mark[z] == self.mark[i] and self.orig[i] == self.orig[z]

    def active(self, x, r):
        h = self.rows[x][r][0]
        owner = self.cover[x].get(h)
        return owner is not None and (
            r + 1 < len(self.rows[x])
            or x + 1 < self.N
            and self.y[x + 1] >= self.threshold[owner[0], h]
        )

    def prices(self, x, r):
        h, p = self.rows[x][r]
        q = w.root(h)
        d = w.degree(h)
        if not self.active(x, r):
            return (cap(self.N) * d,)
        owner, flex = self.cover[x][h]
        borrow = (
            r + 1 == len(self.rows[x])
            and x + 1 < self.N
            and h in self.cover[x + 1]
            and self.cover[x + 1][h][0] == x + 1
        )
        if borrow:
            if (
                self.supplement
                and d == 0
                and w.degree(self.A[owner][q]) > 1
                and owner not in self.full
                and w.degree(self.A[x + 1][q]) > 1
                and self.after.get(x + 1, x + 2) < self.end[x + 1]
            ):
                borrow = False
        if borrow:
            owner, flex = self.cover[x + 1][h]
            if d and not flex:
                return (cap(self.N) * d,)
        v = self.A[owner][q]
        par = h[:-2]
        topdeg = par[-1][2] if par and v >= par + (w.END,) else w.degree(v)
        fg = par + (w.END,) if par and v >= par + (w.END,) else v
        terminal = self.orig[owner] == fg
        saturated = (
            not terminal
            or owner in self.full
            and self.after[owner] < self.end[owner]
            or owner in self.busy
        )
        if (
            borrow
            and owner not in self.full
            and not saturated
            and self.after[owner] == self.end[owner]
        ):
            self.hidden.add(owner)
        if saturated:
            if d:
                return (cap(self.N) * d,)
            return tuple(load(self.K(q), k, self.N) for k in range(topdeg - 1, -1, -1))
        if flex or borrow:
            a = self.rate(owner)[0]
            return (load(a, topdeg - 1, self.N),)
        if d:
            return (cap(self.N) * d,)
        return tuple(load(self.K(q), k, self.N) for k in range(topdeg - 2, -1, -1))

    def payload(self, x):
        if x in self.extra:
            return self.extra[x]
        q = self.mark[x]
        d = self.ord[x]
        i, a = self.cover[x][prev(self.orig[x], q)]
        out = ((q, ()),) if i in self.full or not a else ()
        if x in self.high:
            out = ((q, cap(self.N) * d),)
        elif x in self.paid:
            out = tuple((q, s) for s in self.prices(x, len(self.rows[x]) - 1))
        elif x in self.links:
            z = self.links[x]
            d = self.linked_degree.get(x, d)
            if x in self.excess:
                out = ((q, cap(self.N) * self.excess[x]),)
            if x in self.passive:
                extra = self.column(z, skip=self.passive[x])
                self.intrinsic[x] = len(extra)
                out += extra
                self.extra[x] = out
                return out
            if self.mark[z] == x:
                out = ((q, load(self.rate(z)[0], d - 1, self.N)),) + self.payload(z)
            else:
                out += self.payload(z)
            self.intrinsic[x] = self.intrinsic[z]
            if self.parents[z][1:2] == (x,):
                for k, (r, h) in enumerate(out[: len(out) - self.intrinsic[x]]):
                    level = 0
                    while level < d - 1 and h[level : level + 1] == cap(self.N):
                        level += 1
                    threshold = load(self.K(x), level, self.N)
                    if h >= threshold:
                        if h > threshold or k + 1 < len(out):
                            self.protected.add(z)
                        self.intrinsic[x] = 0
                        out = out[:k] + ((r, cap(self.N) * (level + 1)),)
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
            for k in self.prices(x, r):
                pay(self.parents[x][r], k)
        if (
            self.mark[x] >= 0
            and self.cover[x][prev(self.orig[x], self.mark[x])][0] in self.busy
        ):
            pay(self.mark[x], ())
        elif self.mark[x] >= 0:
            for a, h in self.payload(x):
                pay(a, h)
        return tuple(slots)

    def emit(self, start, stop, *, offset=None, omit=False):
        private = offset is not None
        keep = []
        x = start
        while x < stop:
            keep.append(x)
            if x in self.main and x not in self.paid and not (private and x == start):
                x = self.rate(x)[2]
            else:
                x += 1
        if x != stop:
            raise Inconsistent("内部子树越过右界")
        positions = {}
        out = []
        for x in keep:
            if x in self.hidden or (omit and x == start + 1):
                continue
            if self.max_columns is not None and len(out) >= self.max_columns:
                raise BudgetExceeded("输出列超过本层上限")
            host = (self.N + 1 + offset if private else 0) + len(out)
            positions[x] = host
            if private and x == start:
                out.append(((self.N, ()),))
            else:
                col = self.column(x)
                if not private and any(p not in positions for p, h in col):
                    raise Inconsistent("后列仍引用已消去的父号")
                for pre, count, hide in self.pres(x) if self.supplement else ():
                    if pre < col:
                        continue
                    if hide:
                        col = pre
                        self.hidden.add(x + 1)
                    if col == pre:
                        count -= 1
                    if (
                        self.max_columns is not None
                        and len(out) + count + 1 > self.max_columns
                    ):
                        raise BudgetExceeded("额外列超过本层上限")
                    for _ in range(count):
                        out.append(self._attach(pre, host, positions))
                        host += 1
                        positions[x] = host
                out.append(self._attach(col, host, positions))
        return tuple(out)

    def pres(self, x):
        # 补列的容量表依赖于之前的响应，缓存到当前公共图上。
        if x not in self.pre_cache:
            self.pre_cache[x] = self._pres(x)
        return self.pre_cache[x]

    def _pres(self, x):
        caps = []
        slots = []

        def pay(p, g):
            while slots and slots[-1][0] == p and slots[-1][1] < g:
                slots.pop()
            slots.append((p, g))

        for r, (h, p) in enumerate(self.rows[x][: len(self.parents[x])]):
            if (
                w.degree(h) == 0
                and len(h) == 2
                and h in self.cover[x]
                and self.active(x, r)
            ):
                i, flex = self.cover[x][h]
                q = w.root(h)
                if i not in self.full and w.degree(self.A[i][q]) >= 2:
                    isborrow = (
                        r + 1 == len(self.rows[x])
                        and x + 1 < self.N
                        and h in self.cover[x + 1]
                        and self.cover[x + 1][h][0] == x + 1
                    )
                    if (
                        (not isborrow or w.degree(self.A[x + 1][q]) >= 2)
                        and i != x
                        and (p == q or self.A[p][q] >= w.extend((), q, 1))
                    ):
                        for t in range(i + 1, x):
                            for l, (v, a) in enumerate(self.rows[t]):
                                if (
                                    v == h
                                    and a == p
                                    and self.parents[x][0] <= t
                                    and self.active(t, l)
                                    and (self.A[t][p] < w.extend((), q, 1))
                                ):
                                    break
                            else:
                                continue
                            break
                        else:
                            old = slots[:]
                            pay(p, load(self.rate(i)[0], 1, self.N))
                            u = w.extend((), q, 1)
                            base = w._save(
                                self.P[:x],
                                tuple(
                                    min(g, self.P[a].floor(h))
                                    for a, g in enumerate(self.A[x])
                                ),
                            )
                            last = w._save(
                                self.P[:x],
                                tuple(
                                    min(g, self.P[a].floor(u))
                                    for a, g in enumerate(self.A[x])
                                ),
                            )
                            upper = w.degree(self.A[i][q])
                            basekey = w.extend((), q, upper - 1)
                            through = self.threshold[i, basekey]
                            extra = x + 1 < self.N and self.y[x + 1] >= through
                            hide = (
                                extra
                                and x + 1 in self.main
                                and self.mark[x + 1] == q
                                and self.ord[x + 1] == upper
                                and self.after[x + 1] >= self.end[x + 1]
                            )
                            n = last - base + int(extra)
                            self.pres(p)
                            oldp = next((a for v, a in self.rows[p] if v == h), 0)
                            width = self.widths.get((p, h), 0)
                            if (
                                width
                                and self.orig[p] == u
                                and (self.mark[p] < oldp or (p, h) in self.capped)
                            ):
                                n = min(n, width)
                                self.capped[x, h] = width
                            self.pres(x - 1)
                            oldx = next((a for v, a in self.rows[x - 1] if v == h), -1)
                            carry = 0
                            if (
                                oldx == p
                                and self.mark[x - 1] == p
                                and x - 1 in self.paid
                            ):
                                carry = self.widths.get((x - 1, h), 0)
                            if (x, h) in self.capped:
                                n = max(0, min(n, width - carry - int(not extra)))
                            self.widths[x, h] = n + carry
                            caps.append((tuple(slots), n, hide))
                            slots = old
            for k in self.prices(x, r):
                pay(p, k)
        return tuple(caps)

    def _fold(self, i):
        a = self.mark[i]
        j = i + 1
        if i in self.full:
            return self.K(a), True, self.after[i]
        body = []
        positive = False
        while j < self.after[i]:
            k, t = j + 1, self.end[j]
            positive |= k < t
            if k < t and len(self.parents[k]) > 1:
                q = self.parents[k][1]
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
        h = scope(tuple(body), self.N, graded=True)
        return h, False, j


def predict(y, check=True, *, supplement=True, max_columns=4096):
    """单点拟合。即使通过 BT 标准性校验，仍可能出现逆序或碰撞。"""
    a = Projection(
        tuple(y), check=check, supplement=supplement, max_columns=max_columns
    )
    b = normalize(a.raw())
    if check and not emb.bt_standard(b):
        raise Inconsistent("结果并非目标域内的标准项 " + show_bt(b))
    return b
