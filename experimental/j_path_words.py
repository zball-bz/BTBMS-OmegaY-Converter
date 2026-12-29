"""主干后沿一条链，交替使用裸、J₁、Δ 和各个早名。见 j_path_words.md。"""

from copy import copy
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_name_path as path
from . import j_named_child as child
from . import j_power_path as powers
from . import j_two_names as double
from . import mixed_parents as mp
from .chain_probe import _direct, chain
from .j_exterior import _copy_once, _mixed
from .j_named_forest import _transport
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need

BARE = -2
I = -1


def _add(t, s):
    if s >= 0:
        return double._add(t, s)
    x = len(t)
    return t + (((x - 1, price(1, x) if s == I else ()),),)


class _State(powers._State):
    def __init__(self, x, q):
        b = path._chain(x)
        self.pending = False
        if q == x:
            self.t = _add(b[:-1], q)
            _need(bt_standard(self.t), "不能在这里开始双宿主层")
            raw, pos = names._locate(b)
            self.W, _ = names._open(b, (1,), x - 1)
            self.u = len(self.W) - 1
            self.a = 1
            w = len(raw) - 2 if x > 1 else 0
            self.live = {r: v + w for r, v in pos.items()}
            self.original = {**self.live, 0: 1}
            self.original[x] = self.live[x] = self.u
            self.limits = {1: inf}
            self.pending = True
            self.y = normalize(_decode(self._cap(self.W)))
            return
        if q >= 0:
            super().__init__(x, q)
            if q or x == 1:
                W, u, _ = child._seat(b, (1,), q, 0)
                self.bare = (tuple(W), u)
            else:
                self.bare = (tuple(self.W), self.u)
            return
        self.t = _add(b[:-1], q)
        self.y = mp.invert(self.t)
        if q == BARE:
            raw, self.original = names._locate(self.t)
            self.W = list(wy.rows(raw, check=False))
            self.u = self.a = len(self.W) - 1
            self.original[x] = self.u
            self.live = self.original.copy()
            self.limits = {}
            self.bare = (tuple(self.W), self.u)
            return
        raw, self.original = names._locate(_add(self.t, I))
        self.W = list(wy.rows(raw[:-2], check=False))
        self.u = len(self.W) - 1
        self.a = 1
        self.live = self.original.copy()
        self.live[0] = len(mp.raw(self.t))
        self.limits = {1: I}
        bare = mp.raw(_add(self.t, BARE))[:-1]
        self.bare = (wy.rows(bare, check=False), len(bare) - 1)

    @staticmethod
    def _cap(columns):
        W = columns.copy()
        x = len(W) - 1
        _direct(W, x, W[x][-1][0])
        _mixed(W, x)
        return W

    def _finish(self):
        W = self._cap(self.W)
        r = wy.root(W[-1][1][0])
        try:
            raw, d = _copy_once(W.copy(), r)
            W = list(wy.rows(raw, check=False))
            self._move(r, d)
            self.limits = {a + d if a >= r else a: v for a, v in self.limits.items()}
            self.u += d
            self.a = r + d
        except ValueError:
            pass
        self.W = W
        self.bare = (tuple(W), self.u)
        self.pending = False

    def trial(self, s):
        if s == len(self.t):
            t = _add(self.t, s)
            _need(bt_standard(t), "这里的双宿主不合法")
            W = self.W.copy()
            h = next(
                (
                    h
                    for h, _ in W[self.u]
                    if len(h) == 2
                    and wy.degree(h) == 1
                    and self.limits.get(wy.root(h)) == inf
                ),
                wy.extend((), self.u, 1),
            )
            _direct(W, self.u, h)
            return t, normalize(_decode(self._cap(W))), W
        if self.pending:
            other = copy(self)
            other.live = self.live.copy()
            other.original = self.original.copy()
            other._finish()
            return other.trial(s)
        if s >= 0:
            return super().trial(s)
        t = _add(self.t, s)
        _need(bt_standard(t), "这个费用不允许出现在本处")
        if s == BARE:
            w, r = self.bare
            W = list(w)
            _direct(W, r, wy.extend((), 0, 0))
        else:
            W = self.W.copy()
            r = next(
                (
                    wy.root(h)
                    for h, _ in W[self.u]
                    if len(h) == 2
                    and not wy.degree(h)
                    and wy.root(h) >= self.a
                    and wy.root(h) in self.limits
                ),
                self.u,
            )
            if r != self.u:
                _direct(W, self.u, wy.extend((), r, 0))
            _direct(W, r, wy.extend((), r, 1))
        return t, normalize(_decode(W)), W

    def advance(self, s, trial):
        if s == len(self.t):
            self.t, self.y, self.W = trial
            self.u = len(self.W) - 1
            self.live[s] = self.original[s] = self.u
            r = wy.root(self.W[-1][-1][0])
            self.limits = {i: d for i, d in self.limits.items() if i <= r}
            self.limits[r] = inf
            self.pending = True
            return
        if self.pending:
            self._finish()
        if s >= 0:
            super().advance(s, trial)
            return
        t, y, W = trial
        bare = None
        if s == BARE:
            self.original[len(self.t) - 1] = self.live[len(self.t) - 1] = self.bare[1]
            self.limits = {}
            self.a = len(W) - 1
        else:
            r = wy.root(W[-1][-1][0])
            bound = self.limits.get(r, I)
            self.limits = {j: e for j, e in self.limits.items() if j <= r}
            self.limits[r] = I
            if r == self.u:
                bare = (tuple(W), len(W) - 1)
                W.append(((W[-1][0][0], len(W) - 1),) + W[-1][1:-1])
                self.a = r
            elif bound > I:
                m = len(W)
                W.append(((W[-1][0][0], m - 1),) + W[-1][1:-1])
                W = list(_transport(W, r, m, len(self.W)))
                _direct(W, self.u + m - r, wy.extend((), r, 0))
                self._move(r, m - r)
            else:
                W.pop()
        self.W = W
        self.u = len(W) - 1
        self.original[len(self.t)] = self.live[len(self.t)] = self.u
        self.bare = bare or (tuple(W), self.u)
        self.t, self.y = t, y


def pair(x, labels):
    """x 为主干后第一个宿主的列号。−2 表示裸，−1 表示 J₁，非负数表示所引位置，指向当前宿主时为 Δ。"""
    labels = tuple(labels)
    _need(
        type(x) is int
        and x >= 1
        and labels
        and all(type(s) is int and BARE <= s <= x + i for i, s in enumerate(labels)),
        "链的标号无效",
    )
    state = _State(x, labels[0])
    for i, s in enumerate(labels[1:], 1):
        tr = state.trial(s)
        if i + 1 == len(labels):
            return tr[:2]
        state.advance(s, tr)
    return state.t, state.y


def invert(t):
    t = tuple(t)
    _need(len(t) > 1 and bt_standard(t), "需要标准 BT 表")
    x = next((i for i, c in enumerate(t[1:], 1) if c != ((i - 1, price(2, i)),)), None)
    if x is None:
        return mp.invert(t)
    labels = []
    for i in range(x, len(t)):
        c = t[i]
        _need(len(c) == 1 and c[0][0] == i - 1, "每列应当单笔付给上一列")
        h = c[0][1]
        if not h:
            labels.append(BARE)
        elif h == price(1, i):
            labels.append(I)
        else:
            _need(
                len(h) == 1
                and len(h[0]) == 2
                and h[0][0] == (i, ())
                and not h[0][1][1],
                "后段只允许裸、J₁、Δ 或单个早名",
            )
            labels.append(h[0][1][0])
    z, y = pair(x, labels)
    _need(t == z, "没有完整回写")
    return y


def predict(y):
    """在有限主干和已有早名之间贪心定位，最后检查原样回写。"""
    y = tuple(y)
    _need(len(y) >= 2 and wy.standard(y), "Y 入口必须标准且非平凡")
    for x in range(1, len(y) + 1):
        b, peak = chain(x)
        if y == peak:
            return b
        if y < peak:
            break
    else:
        raise ValueError("没有主干上界")
    for q in range(x, BARE - 1, -1):
        try:
            state = _State(x, q)
        except (ValueError, IndexError, KeyError, ArithmeticError):
            continue
        if state.y <= y:
            break
    else:
        raise ValueError("没有适用的入口")
    for _ in range(2 * len(y) + 1):
        if state.y == y:
            _need(invert(state.t) == y, "入口复写不合")
            return state.t
        for s in range(len(state.t), BARE - 1, -1):
            try:
                tr = state.trial(s)
            except (ValueError, IndexError, KeyError, ArithmeticError):
                continue
            if tr[1] > y:
                continue
            if tr[1] == y:
                _need(invert(tr[0]) == y, "复写不合")
                return tr[0]
            state.advance(s, tr)
            break
        else:
            raise ValueError("没有可接续的孩子")
    raise ValueError("没有在所给词的长度范围内结束")
