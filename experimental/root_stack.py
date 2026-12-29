"""任意多档、任意嵌套深度的同一旧根。见 root_stack.md。"""

from dataclasses import dataclass
from functools import lru_cache

from low.native_bt import _copy

from .high_roots import Root, _need
from .root_matrix import decode


def _valid(rows):
    if not rows:
        return False
    for i, row in enumerate(rows):
        if not row or any(type(x) is not int or x < 0 for x in row):
            return False
        if any(a < b for a, b in zip(row, row[1:])) or 0 in row[:-1]:
            return False
        if i and (row > rows[i - 1] or row == rows[i - 1] and i + 1 == len(rows)):
            return False
        if i + 1 < len(rows) and not row[-1]:
            return False
    return True


def _delta(x, d):
    return (((x, ()), (x, ())),) * d


def _word(rows, argument=None):
    z = 1 + sum(r[-1] for r in rows[:-1])
    if argument is not None:
        _need(argument and rows[-1] == (0,) and len(rows) > 1, "末笔不接受森林")
        owner = z - rows[-2][-1]
        body = tuple(c or ((owner, ()),) for c in _copy(argument, 0, z))
    else:
        body = None
    for k in range(len(rows) - 1, -1, -1):
        r = rows[k]
        d = r[-1]
        if k + 1 < len(rows):
            z -= d
            last = _delta(z, d - 1) + body
        else:
            last = _delta(z, d)
        if k + 1 == len(rows) and argument is not None:
            continue
        c = tuple((0, _delta(z, h)) for h in r[:-1]) + ((0, last),)
        if k:
            c = ((z - rows[k - 1][-1], ()),) + c
        body = (c,)
    return ((),) + body


def _read_bt(t):
    _need(len(t) == 2 and not t[0] and t[1], "需单根两外列")
    x = 1
    row = t[-1]
    terms = []
    while True:
        _need(
            row
            and all(q == 0 and h == _delta(x, len(h)) for q, h in row[:-1])
            and row[-1][0] == 0,
            "只允许相同的旧 0",
        )
        paid = tuple(len(h) for _, h in row[:-1])
        H = row[-1][1]
        j = 0
        while j < len(H) and H[j] == ((x, ()),) * 2:
            j += 1
        if j == len(H):
            return tuple(terms) + (paid + (j,),), None
        d = j + 1
        _need(H[j] and H[j][0] == (x, ()), "次序或首裸父有误")
        terms.append(paid + (d,))
        if len(H[j]) == 1:
            f = tuple(() if c == ((x, ()),) else c for c in H[j:])
            return tuple(terms) + ((0,),), _copy(f, 0, -x - d)
        _need(j + 1 == len(H), "非末列带旧名")
        row = H[j][1:]
        x += d


class _State:
    def __init__(self):
        self.A = [(-1, ()), (0, ())]
        self.D = []
        self.J = [1]

    def prior(self, i):
        return tuple((a, a, h) for a, h in zip(self.J[:i], self.D[:i]))

    def marker(self, i, k):
        a = self.J[i]
        return (len(self.A) - 1, self.prior(i) + tuple((p, a, k) for p in self.J[i:]))

    def bare(self, i):
        a = self.J[i]
        p = self.J[i - 1]
        h = self.D[i - 1]
        return (
            len(self.A) - 1,
            self.prior(i) + ((a, a, 0),) + tuple((q, p, h) for q in self.J[i + 1 :]),
        )

    def direct(self, i, k):
        a = self.J[i]
        return (a, self.prior(i) + ((a, a, k),))

    def prefix(self, k):
        self.A.append(self.direct(len(self.D), k))
        self.D.append(k)
        self.J.append(len(self.A) - 1)

    def shrink(self, i, k):
        a = self.J[i]
        _need(0 < k <= self.D[i], "请求超过所存次数")
        if k == self.D[i]:
            return
        self.A.append(self.marker(i, 0))
        m = len(self.A)
        w = m - a
        src = self.A[a + 1 : -1]
        self.A.append(self.direct(i, k))
        for p, E in src:
            _need(p >= a, "区间离开活动根")
            head = tuple((v, r, d) for v, r, d in E if v < a)
            mid = tuple((a, a, k) if r == a else (a, r, d) for v, r, d in E if v == a)
            tail = tuple(
                (v + w, r + (w if r >= a else 0), d) for v, r, d in E if v >= a
            )
            self.A.append((p + w, head + mid + tail))
        self.J[i:] = [a] + [p + w for p in self.J[i:]]
        self.D.insert(i, k)

    def body(self, i, k, first):
        if first:
            self.A.append(self.direct(i, k))
            self.D.append(k)
        else:
            self.shrink(i, k)
            self.A.append(self.marker(i, k))
        x = len(self.A) - 1
        a = self.J[i]
        E = self.A[x][1] + ((x, a, k),)
        self.A.extend(((x, E), (x + 1, E)))

    def top(self):
        x = len(self.A) - 3
        return x + 2, tuple((q, 1, 0) for q in self.J + [x])

    def anchor(self, i, k, first):
        if not first:
            self.A.append(self.marker(i, 0))
        self.A.append(self.direct(i, k))
        x = len(self.A) - 1
        self.A.extend(((x, self.A[x][1]), (x + 1, ((1, 1, 0),))))

    def write(self, rows):
        if rows == ((0,),):
            return
        for j, row in enumerate(rows):
            for i, k in enumerate(row[:-1]):
                if j:
                    self.shrink(i, k)
                else:
                    self.prefix(k)
            i = len(row) - 1
            k = row[-1]
            if not k:
                self.A.append(self.bare(i) if j else self.direct(i, 0))
                break
            if j + 2 == len(rows) and rows[-1] == (0,):
                self.anchor(i, k, j == 0)
                break
            self.body(i, k, j == 0)
            if j + 1 == len(rows):
                self.A.append(self.top())

    def value(self, c):
        return decode(self.A + [c])[-1]

    def match(self, raw):
        _need(tuple(raw[: len(self.A)]) == decode(self.A), "已走过的前缀不一致")

    def read(self, raw):
        if raw == (1, 2):
            return ((0,),), None
        _need(raw[:2] == (1, 2) and len(raw) >= 3, "需要强首段")
        while len(self.A) < len(raw):
            v = raw[len(self.A)]
            i = len(self.D)
            d = v - self.value(self.direct(i, 0))
            if d < 0:
                break
            self.prefix(d)
            if d == 0:
                _need(len(raw) == len(self.A), "零次已结束")
                return (tuple(self.D),), None
        _need(self.D, "缺少正次根")
        self.A.pop()
        self.J.pop()
        d = self.D.pop()
        rows = []
        cursor = len(self.D)
        while True:
            offset = len(self.A)
            if not rows:
                i = cursor
            else:
                _need(offset < len(raw), "缺少结束标记")
                v = raw[offset]
                for i in range(cursor, len(self.D)):
                    if offset + 1 == len(raw) and i and self.value(self.bare(i)) == v:
                        return tuple(rows) + (tuple(self.D[:i]) + (0,),), None
                    if self.value(self.marker(i, 0)) == v:
                        _need(offset + 1 < len(raw), "缺少探测点")
                        d = raw[offset + 1] - self.value(self.direct(i, 0))
                        _need(0 < d <= self.D[i], "探测次数超出范围")
                        own = raw[offset + 1]
                        aux = 2 * own - raw[self.J[i]]
                        if offset + 2 == len(raw) or raw[offset + 2] == aux:
                            return self.finish_read(raw, rows, i, d)
                        _need(d < self.D[i], "同次不再探测")
                        self.shrink(i, d)
                        cursor = i
                        d = None
                        self.match(raw)
                        break
                    if self.value(self.marker(i, self.D[i])) == v:
                        d = self.D[i]
                        break
                else:
                    raise ValueError("无法确定新的收费表或结束位置")
                if d is None:
                    continue
            if not rows:
                own = raw[offset]
                aux = 2 * own - raw[self.J[i]]
                if offset + 1 == len(raw) or raw[offset + 1] == aux:
                    return self.finish_read(raw, rows, i, d)
            row = tuple(self.D[:i]) + (d,)
            self.body(i, d, not rows)
            self.match(raw)
            rows.append(row)
            if len(raw) == len(self.A) + 1 and self.value(self.top()) == raw[-1]:
                return tuple(rows), None
            cursor = 0

    def finish_read(self, raw, rows, i, d):
        row = tuple(self.D[:i]) + (d,)
        self.anchor(i, d, not rows)
        key = tuple(rows) + (row, (0,))
        t = decode(self.A)
        if raw == t:
            return key, None
        _need(raw[: len(t) - 2] == t[:-2], "末内段没有公共前缀")
        return key, raw[len(t) - 2 :]


def _crown(A):
    t = decode(A)
    if len(t) == 2:
        return t
    i = next(
        (j for j in range(2, len(A)) if not A[j][1] or A[j][1][-1][0] != A[j][0]),
        len(A),
    )
    pre = tuple(
        (p - 1, tuple((j - 1, r - 1, d) for j, r, d in terms)) for p, terms in A[1:i]
    )
    P = decode(pre, explicit_zero=True)
    if i == len(A):
        return P
    p = A[i][0]
    P += (P[p - 1] + 1,)
    if i + 1 == len(A) and t[i] == t[p] + 1:
        return P
    return P + t[1:]


def _unpack(y):
    y = tuple(y)
    _need(y and y[0] == 1, "须以 1 开始")
    if 2 in y:
        return (1,) + y[y.index(2) :]
    _need(len(y) > 1, "需要强词候选")
    A = [(-1, ())]
    row = ()
    for i, v in enumerate(y[1:]):
        c = (i, row + ((i, i, 0),))
        d = v - decode(A + [c], explicit_zero=True)[-1]
        _need(d >= 0, "不是无分隔的对角词")
        row += ((i, i, d),)
        A.append((i, row))
    _need(all(A[i][1][-1][2] > 0 for i in range(1, len(A) - 1)), "对角在早处结束")
    T = [(-1, ()), (0, ())]
    for p, E in A[1:]:
        T.append((p + 1, tuple((j + 1, r + 1, d) for j, r, d in E)))
    return decode(T)


@lru_cache(maxsize=1024)
def _render(rows):
    s = _State()
    s.write(rows)
    return decode(s.A), _crown(s.A)


@dataclass(frozen=True)
class Stack:
    rows: tuple

    def __post_init__(self):
        _need(
            isinstance(self.rows, tuple)
            and all(isinstance(t, tuple) for t in self.rows)
            and _valid(self.rows),
            "层内或层间次数未按规则下降",
        )

    def bt(self):
        return _word(self.rows)

    def raw(self):
        return _render(self.rows)[0]

    def y(self):
        return _render(self.rows)[1]

    def lifted(self, levels):
        """给各个活动的层同时补档。唯一的末裸行不补。"""
        L = tuple(levels)
        _need(self.rows != ((0,),) and all(a > 0 for a in L), "只能补正档")
        return Stack(tuple(r if r == (0,) else L + r for r in self.rows))

    def expand(self, n):
        _need(type(n) is int and n >= 0 and self.rows[-1][-1] > 0, "须以正次数收尾")
        r = self.rows[-1]
        return Stack(self.rows[:-1] + (r,) * n + (r[:-1] + (r[-1] - 1,),))

    def branch(self, n):
        _need(type(n) is int and n >= 0 and self.rows[-1][-1] > 0, "须以正次数收尾")
        y = self.raw()
        inc = y[-1] - 1 - y[-4]
        return y[:-4] + tuple(x + j * inc for j in range(n + 1) for x in y[-4:-1])

    def bracket(self, n):
        _need(type(n) is int and n >= 1, "需要正份")
        m = n - int(self.rows[-1] == (1,))
        z = self.expand(n).raw()
        lo = self.branch(m - 1) if m else self.expand(0).raw()
        hi = self.branch(m)
        _need(lo < z < hi, "没有落在相邻的原生支间")
        return lo, z, hi

    def graft_bt(self, f):
        _need(
            f and len(self.rows) >= 2 and self.rows[-1] == (0,) and f < self.bt(),
            "只允许早于独立末裸入口的非空内段",
        )
        return _word(self.rows, f)

    def graft_y(self, thin):
        """传入内项各分量薄词之拼接。由调用方检验内项早于此处。"""
        _need(
            thin and len(self.rows) >= 2 and self.rows[-1] == (0,),
            "需要没有同层高档的末裸入口",
        )
        y = self.y()
        if thin == (1,):
            s = _State()
            s.write(self.rows)
            return _crown(s.A[:-2])
        if all(t == 1 for t in thin):
            thin = thin[1:]
        return y[:-2] + tuple(y[-2] + r - 1 for r in thin)

    def predecessor(self):
        _need(len(self.rows) >= 2 and self.rows[-1] == (0,), "末行不是一枚裸名")
        r = self.rows[-2]
        return Stack(self.rows[:-2] + (r[:-1] + (r[-1] - 1,),))


def from_bt(t):
    z, a = _read_bt(t)
    _need(a is None, "带有独立内段")
    return Stack(z)


def from_y(y, *, relative=False):
    u = tuple(y)
    raw = u if relative else _unpack(u)
    z, a = _State().read(raw)
    k = Stack(z)
    _need(a is None and (k.raw() if relative else k.y()) == u, "不在对应表内")
    return k


def to_bt(y):
    return from_y(y).bt()


def to_y(t):
    return from_bt(t).y()


def as_stack(value):
    if isinstance(value, Stack):
        return value
    _need(isinstance(value, Root), "需要根部路径或层次表")
    rows = tuple((d,) for d, r in value.runs for _ in range(r)) + ((value.tail,),)
    return Stack(rows)
