"""单链任意次数候选。高度为裸、J_d、N_d(q) 或 L_d。参见 j_unary.md。"""

from copy import copy
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from .chain_probe import _delta, _direct
from .j_exterior import _copy_once, _mixed
from .j_grade_names import _crop
from .j_named_forest import _transport
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _at(x, d=0):
    return wy.extend((), x, d)


def _price(x, d, s):
    if not d or s == inf:
        return _delta(x) * d
    if s == -1:
        return price(d, x)
    return _delta(x) * (d - 1) + (((x, ()), (s, ())),)


def _append(t, k):
    x = len(t)
    return t + (((x - 1, _price(x, *k)),),)


def _key(x, h):
    if not h:
        return 0, inf
    d = len(h)
    _need(h[:-1] == _delta(x) * (d - 1), "只允许已有双宿主串后的末笔变化")
    if h[-1] == ((x, ()),):
        return d, -1
    c = h[-1]
    _need(
        len(c) == 2 and c[0] == (x, ()) and not c[1][1] and 0 <= c[1][0] <= x,
        "末高含有额外付款或内名",
    )
    return d, inf if c[1][0] == x else c[1][0]


def _point(W, p, h):
    _direct(W, p, h)
    return len(W) - 1


def _minus(W):
    x = len(W) - 1
    W.append(((W[x][0][0], x),) + W[x][1:-1])
    return x + 1


def _complete(W):
    x = len(W) - 1
    _direct(W, x, W[x][-1][0])
    _mixed(W, x)


class _State:
    def __init__(self):
        self.W = [(), ((_at(0), 0),)]
        self.x = self.base = 1
        self.live = {0: 1}
        self.original = {0: 1}
        self.cost = {}
        self.bare = (((),), 0)
        self.pending = None

    def _move(self, r, w):
        for j in self.live:
            if self.live[j] >= r:
                self.live[j] += w
            if self.original[j] > r:
                self.original[j] += w

    def _shift_first(self):
        b = wy.root(self.W[-1][1][0])
        try:
            y, w = _copy_once(self.W.copy(), b)
        except ValueError:
            return 0
        self.W = list(wy.rows(y, check=False))
        self._move(b, w)
        self.cost = {i + w if i >= b else i: k for i, k in self.cost.items()}
        self.base = b + w
        return w

    def _activate(self, r, dest, named):
        """试探后仍需保留费用。先降当前锚再搬运旧的实列。"""
        stop = len(self.W) - 2
        parent = self.W[-2][0][1]
        if named:
            _mixed(self.W, dest)
            delta = self._shift_first()
            r += delta
            parent += delta
            stop += delta
            m = len(self.W)
            self.W.append(self.W[-2][:-1])
        else:
            m = _minus(self.W)
        self.W = list(_transport(self.W, r, m, stop))
        self._move(r, m - r)
        d, _ = self.cost[r]
        self.x = _point(self.W, parent + m - r, _at(r, d - 1))
        self.bare = tuple(self.W), self.x

    def _select(self, k):
        return next(
            (
                r
                for h, _ in self.W[self.x]
                for r in (wy.root(h),)
                if len(h) == 2
                and wy.degree(h) == 0
                and r >= self.base
                and r in self.cost
                and self.cost[r] >= k
            ),
            self.x,
        )

    def _expose(self, r, d, s, last):
        """返回实际使用的开口情形和混合孩子的活动父。"""
        W, x = self.W, self.x
        if s == -1:
            dest = 0
        elif s == inf:
            # L_d 没有自己的早名。取大于所有已有点的占位号。
            dest = len(W)
        elif last:
            dest = self.original[s]
        else:
            dest = self.live[s]
        g = _at(r, d)
        upper = self.cost.get(r, (0, -1))
        if r == x:
            _point(W, x, g)
            return "primary", dest
        if s == -1 or dest < r or dest == r and (last or upper[0] == d):
            _point(W, x, _at(r))
            _point(W, r, g)
            return "low", dest
        if upper[0] > d:
            _point(W, x, _at(r))
            _point(W, r, _at(r, d + 1))
            u = _decode(W)
            width = len(u) - 1 - r
            v = wy.step(u, 1, check=False)
            self._move(r, width)
            dest += width
            stop = g if s == inf or s == len(self.live) - 1 else wy.extend(g, dest, 0)
            self.W = _crop(v, stop, _at(r + width))
            if stop != g:
                _point(self.W, dest, g)
                return "visible", dest
            return "primary", dest
        if s == inf:
            _point(W, x, g)
            return "primary", dest
        eta = next(
            (
                h
                for h, _ in W[x]
                if h[:-2] == g[:-1] and not wy.degree(h) and wy.root(h) >= dest
            ),
            None,
        )
        if eta:
            _point(W, x, eta)
            _point(W, wy.root(eta), g)
            return ("visible" if wy.root(eta) == dest else "primary"), dest
        _need(any(h == g for h, _ in W[x]), "已有低标不能继续付到目标旧名")
        _point(W, x, g)
        return "primary", dest

    def write(self, i, k, last):
        d, s = k
        if self.pending is not None:
            if k < self.pending:
                _complete(self.W)
                self.x += self._shift_first()
                self.bare = tuple(self.W), self.x
            self.pending = None
        if not d:
            prior, p = self.bare
            self.W = list(prior)
            self.x = _point(self.W, p, _at(0))
            self.original[i - 1] = self.live[i - 1] = p
            self.base = self.x
            self.cost = {}
            self.bare = tuple(self.W), self.x
        else:
            r = self._select(k)
            upper = self.cost.get(r, (0, -1))
            kind, dest = self._expose(r, d, s, last)
            if last:
                if s == inf:
                    _complete(self.W)
                elif s != -1:
                    _mixed(self.W, self.original[s])
                return
            self.cost = {h: v for h, v in self.cost.items() if h <= r}
            self.cost[r] = k
            if s == inf:
                self.x = len(self.W) - 1
                self.bare = tuple(self.W), self.x
                self.pending = k
            elif s == -1 and r == self.x:
                self.bare = tuple(self.W), len(self.W) - 1
                self.x = _minus(self.W)
            elif kind == "low" and dest < r and k < upper:
                self._activate(r, dest, s != -1)
            elif kind in ("visible", "low"):
                self.W.pop()
                if kind == "low" and d > 1:
                    self.W.pop()
                    _point(self.W, self.x, _at(r, d - 1))
                self.x = len(self.W) - 1
                self.bare = tuple(self.W), self.x
            else:
                if s == i - 1 and dest < r:
                    dest = r
                _mixed(self.W, dest)
                if not self._shift_first():
                    b = wy.root(self.W[-1][1][0])
                    self.base = next(
                        (
                            wy.root(h)
                            for h, _ in self.W[-3]
                            if len(h) == 2 and wy.root(h) > b
                        ),
                        b,
                    )
                self.bare = tuple(self.W), len(self.W) - 3
                self.W.append(self.W[-2][:-1])
                self.x = len(self.W) - 1
        self.original[i] = self.live[i] = self.x

    def close(self, i, k):
        ending = copy(self)
        ending.W = self.W.copy()
        ending.live = self.live.copy()
        ending.original = self.original.copy()
        ending.cost = self.cost.copy()
        ending.write(i, k, True)
        return normalize(_decode(ending.W))


def invert(t):
    """BT 直接读入。只调用两个记号的原生规则与 Y 正规化。"""
    t = tuple(t)
    _need(t and not t[0] and bt_standard(t), "需要标准单根表")
    if len(t) == 1:
        return (1,)
    state = _State()
    for i, c in enumerate(t[1:], 1):
        _need(len(c) == 1 and c[0][0] == i - 1, "每个非根点只应向上一列付一笔")
        k = _key(i, c[0][1])
        state.write(i, k, i + 1 == len(t))
    y = normalize(_decode(state.W))
    _need(wy.standard(y), "未生成原生标准词")
    return y


def pair(labels):
    """(0,None) 为裸，(d,None) 为 L_d，(d,-1) 为 J_d，(d,q) 为 N_d(q)。"""
    t = ((),)
    for d, s in labels:
        _need(
            type(d) is int
            and d >= 0
            and (s is None or d > 0 and type(s) is int and -1 <= s < len(t)),
            "次数或早名位置不符",
        )
        t = _append(t, (d, inf if s is None else s))
    return t, invert(t)


def _fees(x, D):
    for d in range(D, 0, -1):
        yield d, inf
        for s in range(x - 1, -2, -1):
            yield d, s
    yield 0, inf


def predict(y):
    """逐个选择当前最大未越界的合法付款，最后完整回写。"""
    y = tuple(y)
    _need(y and wy.standard(y), "需给非空标准单根 Y")
    if len(y) == 1:
        return ((),)
    state = _State()
    t = ((),)
    D = y[1] - 2
    for i in range(1, 2 * len(y) + 1):
        for k in _fees(i, D):
            new = _append(t, k)
            if not bt_standard(new):
                continue
            try:
                z = state.close(i, k)
            except (ValueError, IndexError, ArithmeticError, KeyError):
                continue
            if z > y:
                continue
            if z == y:
                _need(invert(new) == y, "逆读没有原样复写")
                return new
            state.write(i, k, False)
            t = new
            break
        else:
            raise ValueError("未找到不超过输入的后继")
    raise ValueError("超过有限读回界")
