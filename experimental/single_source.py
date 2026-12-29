"""单高源词的收费试验。单行族以外已有反例，见 single_source.md §7。"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent
from low.native_bt import show_bt
from low.static_norm import rise
from .ladder import _ends
from . import query_price as qp

LOW = (1, 3, 8)
HIGH = (1, 3, 8, 14)
ONE = ((),)


def _height(h, owner):
    """非增单行森林。空字是裸槽，ONE 是一枚单裸宿主高。"""
    out = []

    def emit(forest, p):
        for children in forest:
            out.append(((p, ()),))
            emit(children, owner + len(out))

    emit(h, owner)
    return tuple(out)


def _forest(selected, end):
    """忘掉非选点，按底祖先继承父号，再对每组孩子作康托尔正规和。"""
    stack = []
    roots = ()
    for i in selected:
        while stack and end[stack[-1][0]] <= i:
            _, h = stack.pop()
            if stack:
                stack[-1][1] = rise(stack[-1][1], h)
            else:
                roots = rise(roots, h)
        stack.append([i, ()])
    while stack:
        _, h = stack.pop()
        if stack:
            stack[-1][1] = rise(stack[-1][1], h)
        else:
            roots = rise(roots, h)
    return roots


class Strip:
    def __init__(self, word):
        self.y = w = tuple(word)
        if not (LOW <= w < HIGH) or any(n < 3 for n in w[1:]):
            raise ValueError("只处理 [1,3,8] 到 [1,3,8,14) 之间首根以外数字均至少为 3 的词")
        self.n = n = len(w)
        self.end = _ends(w, True)
        self.parents = []
        self.keys = []
        self.upper = []
        self.users = defaultdict(list)
        self.main = []
        self.owner = [None] * n
        self.hidden = set()
        self.witnesses = []
        first = None
        for i, row in enumerate(wy.rows(w)):
            if any(h[0][1] != 0 for h, _ in row):
                raise ValueError("出现根 0 以外的实地址")
            a = -1
            if row and wy.degree(row[-1][0]):
                h, a = row[-1]
                if h != wy.extend((), 0, 1):
                    raise ValueError("超出单层高标")
                row = row[:-1]
            if any(wy.degree(h) for h, _ in row):
                raise ValueError("一个位置有两枚高标")
            p = tuple(r for h, r in row)
            self.parents.append(p)
            self.keys.append(tuple(wy.root(h) for h, r in row))
            self.upper.append(a)
            if a > 0:
                if p[-1] != a or self.upper[a] != 0:
                    raise ValueError("末复合低行未直接付给单层上父")
                self.users[a].append(i)
            if a == 0 and p[0] == 0:
                first = i
                self.main.append(i)
            self.owner[i] = first

        self.width = [1] * n
        live = n
        for i in range(n - 1, 0, -1):
            p = self.parents[i - 1]
            if (
                self.upper[i - 1] >= 0
                and self.upper[i] >= 0
                and self.parents[i] == (i - 1,) * (len(p) + 1)
            ):
                self.width[i - 1] = self.width[i] + 1
                if self.end[i] <= live:
                    self.hidden.add(i)
                    continue
            live = i

        for q, sites in self.users.items():
            if self.width[q] != 2 or sites[0] != q + 1:
                raise ValueError("共享点不形成单层初始对")
            for t in sites:
                if t + 1 < self.end[t] and self.parents[t + 1][1:2] == (t,):
                    raise ValueError("有第二低行经过共享点")
        self.bound = {i: self._hot(i) for i in self.main}
        self.warm = {i: self._hot(i) for sites in self.users.values() for i in sites}

    def _active(self, i):
        return i + 1 < self.n or self.upper[i] >= 0 or len(self.parents[i]) > 1

    def _base(self, i, q):
        return next((u for u in self.users.get(q, ()) if u < i < self.end[u]), None)

    def _hot(self, t):
        i = t + 1
        if i < self.end[t] and self._active(i):
            return True
        q = self.upper[t]
        if i >= self.n or q <= 0 or self.parents[t][0] == q:
            return False
        a = self._base(t, q)
        return a is not None and i < self.end[a] and (
            self.parents[i][0] > a or self._active(i)
        )

    def _direct(self, i, q):
        while i > q:
            r = self.keys[i].index(q)
            p = self.parents[i][r]
            if p == q:
                return i
            i = p
        raise Inconsistent("复合低行没有原位直付点")

    def _quote(self, i, q, cold=False):
        a = self._base(i, q)
        if a is None:
            return ONE if cold else ()
        z = self._direct(i, q)
        if z <= a:
            raise Inconsistent("用到了底行以外的共享点接续")
        selected = []
        release = ()
        exit_parent = None
        for v in self.users[q]:
            if not a < v < z:
                continue
            selected.append(v)
            if z < self.end[v]:
                continue
            p = self.parents[self.end[v]][0]
            if z >= self.end[p]:
                continue
            if v + 1 < self.end[v] and self.upper[v + 1] != q:
                release = _forest(selected + [v + 1], self.end)
                exit_parent = p
            elif p == exit_parent and v + 1 < self.end[v]:
                release = ()
                exit_parent = None
        h = _forest(selected + [z], self.end)
        infinite = any(h)
        if infinite:
            h += ONE
        h = max(h, release)
        if cold:
            h += ONE
        self.witnesses.append((i, q, a, z, tuple(selected), infinite, release, h))
        return h

    def _eta(self, i, r):
        q = self.keys[i][r]
        if q not in self.users or self.upper[i] == q:
            return ()
        if r + 1 == len(self.parents[i]) and self.upper[i] < 0:
            a = self._base(i, q)
            j = i + 1
            if a is None or j == self.n or self.y[j] < self.y[a]:
                return ()
            if self.upper[j] == q and self.parents[j][0] == q and not self.warm[j]:
                if self.end[j] == j + 1:
                    self.hidden.add(j)
                return ONE
        return self._quote(i, q)

    def raw(self):
        out = [()]
        self.witnesses.clear()
        positions = {0: 0}
        for i in range(1, self.n):
            if i in self.hidden:
                continue
            x = positions[i] = len(out)
            slots = []
            K = (((x, ()), (0, ())),)
            I = _height(ONE, x)

            def put(p, h):
                while slots and slots[-1][0] == positions[p] and slots[-1][1] < h:
                    slots.pop()
                slots.append((positions[p], h))

            for r, p in enumerate(self.parents[i]):
                if r:
                    value = _height(self._eta(i, r), x)
                elif not self._active(i):
                    value = ()
                else:
                    f = self.owner[i]
                    if (
                        len(self.parents[i]) == 1
                        and self.upper[i] < 0
                        and i + 1 in self.bound
                    ):
                        f = i + 1
                        if self.end[f] == f + 1:
                            self.hidden.add(f)
                    value = K if self.bound[f] else I
                put(p, value)

            q = self.upper[i]
            if q >= 0:
                if q > 0 or i in self.users:
                    t = i if q else i + 1
                    if self.warm[t]:
                        put(q, K)
                        put(q, ())
                    else:
                        put(q, _height(self._quote(t, self.upper[t], True), x))
                elif self.bound[self.owner[i]]:
                    for _ in range(self.width[i]):
                        put(0, ())
            out.append(tuple(slots))
        return tuple(out)


@lru_cache(maxsize=4096)
def _compute(w):
    return qp.normalize(Strip(w).raw())


def predict(word, *, check=True):
    """仅供诊断。标准性和首支筛查均不能保证等秩。"""
    b = _compute(tuple(word))
    if check and not bt_standard(b):
        raise Inconsistent("候选结果未通过真实 BT 标准性")
    if check and len(word) > 3:
        last = wy.rows(tuple(word), check=False)[-1][-1]
        if wy.degree(last[0]) == 0 or last[1] != 0:
            lower = wy.step(word, 1, check=False)
            if lower >= LOW and _compute(lower) >= b:
                raise Inconsistent("此点的第一支已否定这项试验收费")
    return b


def obstruction(r=1):
    """构造带相同长前缀、最后一个未标孩子不同的检验输入。"""
    if r < 0:
        raise ValueError("参数不能为负")
    a = (13, 18, 23)
    u = tuple(range(24, 25 + r))
    v = u[:-1] + (u[-2],) if r else (24,)
    if not r:
        u = (25,)
    w = LOW + a + u + (16,) + a + v + (18,)
    z = wy.step(w, 1)
    assert z < w and wy.standard(z)
    s, t = _compute(w), _compute(z)
    assert bt_standard(s) and bt_standard(t)
    return w, z, s, t


if __name__ == "__main__":
    import sys
    from low import parse_y

    if sys.argv[1:2] == ["--obstruction"]:
        w, z, s, t = obstruction(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
        print("上项", w, show_bt(s))
        print("第一支", z, show_bt(t))
        print("第一支的试验值严格大于上项的试验值", s < t)
    else:
        for s in sys.argv[1:]:
            print(s, show_bt(predict(parse_y(s))))
