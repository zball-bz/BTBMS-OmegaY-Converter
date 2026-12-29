"""多名头末笔为任意多个双宿主。见 j_high_returned.md。"""

from dataclasses import dataclass
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy, bt_step

from . import j_crossing_names as names
from . import j_nested_names as nested
from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_recursive_names as rec
from . import j_returned_names as single
from .j_exterior import _mixed, _path
from .j_prices import _decode
from .reverse_open import _need


def _delta(u, d):
    return (((u, ()), (u, ())),) * d


def _head(t):
    """第一返回值是末多名列的前一位置。前面有 g−1 个双宿主时它等于 x+g−1。"""
    x = len(t) - 1
    _need(x >= 1 and all(len(c) == 1 for c in t[1:]) and not t[0], "须给单根单槽")
    p, h = t[-1][0]
    _need(
        h
        and h[:-1] == _delta(x, len(h) - 1)
        and len(h[-1]) >= 3
        and h[-1][0] == (x, ()),
        "末高度要求多名",
    )
    c = h[-1]
    _need(all(r < x for r, _ in c[1:]), "出现宿主名")
    return x + len(h) - 1, p, c


def _replace(t, h):
    _, p, c = _head(t)
    return t[:-1] + (((p, t[-1][0][1][:-1] + (c[:-1] + ((c[-1][0], h),),)),),)


def _upper(t):
    x, p, row = _head(t)
    h = row[-1][1]
    d = len(h)
    _need(d >= 2 and h == _delta(x + 1, d), "末内价要有至少两个双宿主")
    return x, p, row, d


def unroll(t, n, *, compact=False):
    """真支。compact=True 还会删掉最内层剩余的 d-1 个双宿主。"""
    _need(type(n) is int and n >= 0, "份数须为非负整数")
    x, _, row, d = _upper(t)
    u = x + 1
    P = row[1:-1]
    r = row[-1][0]
    h = () if compact else _delta(u + n * d, d - 1)
    for i in range(n - 1, -1, -1):
        y = u + i * d
        copy = _copy((P,), u, (i + 1) * d)[0]
        h = _delta(y, d - 1) + (((y, ()),) + copy + ((r, h),),)
    return _replace(t, h)


def recover(b):
    """识别上端、正份及是否截短。"""
    x, _, row = _head(b)
    h = row[-1][1]
    u = x + 1
    d = len(h)
    _need(d >= 2, "不在多次回抄的语法内")
    t = _replace(b, _delta(u, d))
    n = 0
    while len(h) == d and h[-1]:
        n += 1
        h = h[-1][-1][1]
    _need(
        n and bt_standard(t) and unroll(t, n, compact=not h) == b,
        "正份或截短式没有完整复写",
    )
    return t, n, not h


class _Trace(names._Stack):
    def _take(self, i, prior, final):
        self.previous = (
            prior,
            self.W[-1][-1][0],
            self.lower.get(len(self.frames), False),
        )
        return super()._take(i, prior, final)

    def _end(self, i, s, first):
        _need(s == inf and not first, "不是在多名头上终结")
        self.actor = i
        return self


def _prepare(t):
    x, p, row, d = _upper(t)
    path = _path(t)
    fields = names._parse(
        x, (((x, ()),) + row[1:-1] + ((row[-1][0], _delta(x + 1, 1)),),), path
    )
    origin = len(t) - 1
    grade = x - origin + 1
    head = t[:-1] + (((p, trees.height(origin, grade, fields[0][0])),),)
    bare = fields[0][1] is None
    if bare:
        top = max(trees.key(j, c[0][1])[2] for j, c in enumerate(head[1:], 1)) + ((),)
        state = _Trace(trees._build(lists._term(head, (top,)), lists._Capture))
    else:
        state = _Trace(nested._start(head))
    state.ids = path
    state.sequence(fields, first_bare=bare)
    return state, d


def _anchor(state, d):
    i = state.actor
    low, j = state.W[-1][-1]
    a = next(
        (
            a
            for h, _ in state.W[j]
            for a in (wy.root(h),)
            if len(h) == 2
            and not wy.degree(h)
            and h >= low
            and a >= state.bases[i]
            and state.masks[i].get(a, (-1, -1)) >= (d, inf)
        ),
        j,
    )
    return a


def _activate(state, d):
    a = _anchor(state, d)
    active = rec._advance(state, a, d, inf)
    x = len(state.W) - 2
    p = getattr(state, "pivot", x)
    _need(0 < p <= x, "需要一枚可用的实锚")
    return _mixed(state.W, p), a, active, p


def _restore(state, u, cut, p, n, terminal):
    prior, mark, was_low = cut
    w = wy.step(u, n, check=False)[:-2]
    if p < len(u) - 4:
        shift = n * (len(u) - 1 - p)
        state.pivot = p + shift
        mark = wy.moved(mark, p, shift)
    state.W = list(wy.rows(w, check=False))
    state.W[-1] = tuple((h, j) for h, j in state.W[-1] if h <= mark)
    _need(state.W[-1] and state.W[-1][-1][0] == mark, "试开后找不到原来的旧名分界")
    if was_low:
        state.lower[len(state.frames)] = True
    state._take(state.actor, prior, terminal)


@dataclass(frozen=True)
class Entry(single.Entry):
    def actual(self, n):
        """直接在最后一次回抄时付余价。此写法不用于包夹证明。"""
        _need(type(n) is int and n > 0, "须取正份")
        state, d = _prepare(self.t)
        prior, mark, low = state.previous
        u, a, offset, p = _activate(state, d)
        _restore(state, u, (prior, wy.moved(mark, a, offset), low), p, n, False)
        if d == 2:
            return names._Stack._end(state, state.actor, inf, False)
        return _activate(state, d - 1)[0]

    def positive(self, n):
        """只使用通过单段或两段有限入口条件的真支公式。"""
        return witness(self.t).word(n)

    def compare(self, n):
        q = unroll(self.t, n, compact=True)
        b = unroll(self.t, n)
        a = bt_step(self.t, n - 1)
        _need(
            a < q < b and b == bt_step(self.t, n) and bt_standard(q),
            "原生 BT 包夹未通过",
        )
        _need(
            recover(q) == (self.t, n, True) and recover(b) == (self.t, n, False),
            "正份和截短没有反读",
        )
        u, v, z = self.branch(n - 1), self.branch(n), self.word(n)
        _need(
            wy.step(self.raw, n - 1, check=False) == u
            and wy.step(self.raw, n, check=False) == v,
            "Y 平移未通过",
        )
        lo, y, hi = map(normalize, (u, z, v))
        _need(lo < y < hi, "相邻支未包夹")
        return q, b, lo, y, hi

    def locate(self, y):
        _need(
            normalize(self.raw[:-1]) < y < normalize(self.raw), "不在此上端的正份区间"
        )
        i, j = 0, 1
        while normalize(self.branch(j)) < y:
            i, j = j, 2 * j
        while i + 1 < j:
            k = (i + j) // 2
            if normalize(self.branch(k)) < y:
                i = k
            else:
                j = k
        return j

    def predict(self, y):
        y = tuple(y)
        n = self.locate(y)
        if normalize(self.word(n)) == y:
            return unroll(self.t, n, compact=True)
        if normalize(self.positive(n)) == y:
            return unroll(self.t, n)
        raise ValueError("没有复写到当前的正份或截短式")


@lru_cache(maxsize=2048)
def certify(t):
    _need(bt_standard(t), "须给真标准上端")
    state, d = _prepare(t)
    prior, mark, low = state.previous
    u, a, offset, p = _activate(state, d)
    x = len(u) - 4
    _restore(state, u, (prior, wy.moved(mark, a, offset), low), p, 0, True)
    v = _decode(state.W)
    _need(
        len(v) == x + 1 and v[:-1] == u[:x] and v[-1] <= u[x], "终结列没有在旧位置减小"
    )
    A, e, j = wy.cut(u, check=False)
    L = wy.extend((), 0, 0)
    _need(
        j == p and e[:p] == A[p] and e[p] == L and max(e[p:]) == L and u[-1] - 1 > u[p],
        "未取得只加最低行的接缝",
    )
    _need(
        all(c[p] for c in A[p + 1 : -1])
        and (p == x or wy.encode(v, check=False)[-1][p]),
        "复制块越过了实锚",
    )
    return Entry(t, u, p, u[x] - v[-1])


@lru_cache(maxsize=2048)
def witness(t):
    """优先用一次平移。若原始词还需额外探测，试两次平移。"""
    from . import j_high_split as split
    from . import j_high_witness as direct

    try:
        return direct.certify(t)
    except ValueError:
        return split.certify(t)


@lru_cache(maxsize=8192)
def invert(t):
    """从上端、截短式或真支得到 Y 候选。"""
    x, _, row = _head(t)
    h = row[-1][1]
    if len(h) >= 2 and h == _delta(x + 1, len(h)):
        return normalize(certify(t).raw)
    b, n, short = recover(t)
    e = certify(b)
    return normalize(e.word(n) if short else e.positive(n))


def predict(y, *, max_nodes=None):
    """不预给 BT 上端，先还原到一次双宿主，再试前缀及其正份。"""
    y = tuple(y)
    _need(len(y) > 1 and wy.standard(y) and 1 not in y[1:], "须给单根真标准 Y")
    book = trees._bodies(y, max_nodes)
    D = y[1] - 2
    budget = sum(y) if max_nodes is None else max_nodes

    def probe(term):
        try:
            x, _, c = _head(term)
        except ValueError:
            return None
        if c[-1][1] != _delta(x + 1, 1):
            return None
        for d in range(2, budget + 1):
            upper = _replace(term, _delta(x + 1, d))
            try:
                data = certify(upper)
                v = normalize(data.raw)
                if v == y:
                    return upper
                if v > y:
                    return data.predict(y)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                return None
        return None

    t = ((),)
    for _ in range(budget):
        for z in trees._choices(t, book, D):
            try:
                v = trees._encode(z)
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
            if v <= y:
                t = z
                break
        else:
            raise ValueError("没有可行的外层前缀")
        x = len(t) - 1
        d, s, _ = trees.key(x, t[-1][0][1])
        if d >= 1 and 0 <= s < inf:
            # 早先的外层单槽也可能带旧名，尚未到达真正的末列。
            try:
                target = names._grow(t, y, budget, probe)
                if invert(target) == y:
                    return target
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    raise ValueError("超过旧名预算")
