"""单链任意穿插裸、J₁、K_s、Δ、J₂。见 j_degree_two_path.md。"""

from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_path_words as words
from .chain_probe import _direct, chain
from .j_exterior import _copy_once, _mixed
from .j_grade_names import _crop
from .j_named_forest import _transport
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need

J2 = "J2"


def _append(t, s):
    if s == J2:
        return t + (((len(t) - 1, price(2, len(t))),),)
    return words._add(t, s)


class _State(words._State):
    def __init__(self, x, q, bound):
        super().__init__(x, q)
        # 用本次读写中不可能成为父号的整数登记二次锚，和 Δ 的 inf 分开。
        self.second = bound + 1
        self.preset = None

    def _second_root(self):
        return next(
            (
                wy.root(h)
                for h, _ in self.W[self.u]
                if len(h) == 2
                and not wy.degree(h)
                and self.limits.get(wy.root(h)) == self.second
            ),
            self.u,
        )

    def _open(self, s, *, terminal=False):
        if self.preset is not None:
            return list(self.preset)
        if not terminal:
            return super()._open(s)
        active = self.live
        self.live = self.original
        try:
            return super()._open(s, terminal=True)
        finally:
            self.live = active

    def _lower(self, s, *, continuing=False):
        """若一次费用要在当前可见的二次层内开出一份，恢复相应的实列。"""
        if s < 0 or self.pending:
            return None
        x = len(self.t)
        if s == x:
            r = next(
                (
                    wy.root(h)
                    for h, _ in self.W[self.u]
                    if len(h) == 2
                    and wy.degree(h) == 1
                    and self.limits.get(wy.root(h)) in (self.second, inf)
                ),
                None,
            )
        else:
            r = next(
                (
                    wy.root(h)
                    for h, _ in self.W[self.u]
                    if len(h) == 2
                    and not wy.degree(h)
                    and wy.root(h) >= self.a
                    and self.limits.get(wy.root(h), -2) >= s
                ),
                None,
            )
            dest = self.original[s] if not s and not continuing else self.live[s]
            if r is None or dest < r or dest == r and not continuing:
                return None
        if r is None or self.limits.get(r) != self.second:
            return None
        W = self.W.copy()
        _direct(W, self.u, wy.extend((), r, 0))
        _direct(W, r, wy.extend((), r, 2))
        upper = _decode(W)
        width = len(upper) - 1 - r
        g = wy.extend((), r, 1)
        v = wy.step(upper, 1, check=False)
        stop = g if s >= x - 1 else wy.extend(g, dest + width, 0)
        W = _crop(v, stop, wy.extend((), r + width, 0))
        if s < x - 1:
            _direct(W, dest + width, g)
        return W, r, width

    def trial(self, s):
        goal = _append(self.t, s)
        _need(bt_standard(goal), "当前列不允许这一笔")
        if s == J2:
            r = self._second_root()
            W = self.W.copy()
            if r != self.u:
                _direct(W, self.u, wy.extend((), r, 0))
            _direct(W, r, wy.extend((), r, 2))
            return goal, normalize(_decode(W)), W
        extra = self._lower(s)
        if extra is None:
            return super().trial(s)
        W, r, width = extra
        if s == len(self.t):
            V = self._cap(W)
        else:
            v = self.original[s]
            V = W.copy()
            _mixed(V, v + width if v > r else v)
        return goal, normalize(_decode(V)), W

    def _restart_lower(self, t, y, W, s, r, dest):
        """旧高收得比这一笔多。先把仍被遮住的旧分量开出，再重写当前层。"""
        stop = len(W) - 2
        parent = W[-2][0][1]
        _mixed(W, dest)
        a = wy.root(W[-1][1][0])
        try:
            raw, delta = _copy_once(W.copy(), a)
            W = list(wy.rows(raw, check=False))
            self._move(a, delta)
            self.limits = {
                j + delta if j >= a else j: e for j, e in self.limits.items()
            }
            r += delta
            parent += delta
            stop += delta
            self.a = a + delta
        except ValueError:
            pass
        m = len(W)
        W.append(W[-2][:-1])
        W = list(_transport(W, r, m, stop))
        _direct(W, parent + m - r, wy.extend((), r, 0))
        self._move(r, m - r)
        self.limits = {i: k for i, k in self.limits.items() if i <= r}
        self.limits[r] = s
        self.u = len(W) - 1
        self.original[len(self.t)] = self.live[len(self.t)] = self.u
        self.t, self.y, self.W = t, y, W
        self.bare = (tuple(W), self.u)

    def advance(self, s, tr):
        t, y, W = tr
        if s == J2:
            r = self._second_root()
            self.bare = (tuple(W), len(W) - 1)
            if r == self.u:
                W.append(((W[-1][0][0], len(W) - 1),) + W[-1][1:-1])
            else:
                W = self.W.copy()
                _direct(W, self.u, wy.extend((), r, 1))
                self.bare = (tuple(W), len(W) - 1)
            self.limits = {i: k for i, k in self.limits.items() if i <= r}
            self.limits[r] = self.second
            self.u = len(W) - 1
            self.W = W
            self.t = t
            self.y = y
            self.pending = False
            self.original[len(t) - 1] = self.live[len(t) - 1] = self.u
            return
        if self.pending and s != len(self.t):
            self._finish()
        lower = self._lower(s, continuing=True)
        if lower:
            W, r, width = lower
            tr = t, y, W
            self._move(r, width)
            self.preset = tuple(W)
        elif 0 <= s < len(self.t):
            W = self._open(s)
            r = wy.root(W[-1][-1][0])
            dest = self.live[s]
            tr = t, y, W
            if (
                self.limits.get(r, -1) > s
                and dest < r
                and W[-2][-1][0] == wy.extend((), r, 0)
            ):
                self._restart_lower(t, y, W, s, r, dest)
                return
        try:
            super().advance(s, tr)
        finally:
            self.preset = None


def pair(labels):
    """按整串费用计算。J₂ 记为字符串 J2，整数费用的约定同 j_path_words。"""
    labels = tuple(labels)
    _need(
        labels
        and all(
            s == J2 or type(s) is int and -2 <= s <= i for i, s in enumerate(labels, 1)
        ),
        "链上的费用符号不合法",
    )
    x = next((i for i, s in enumerate(labels, 1) if s != J2), None)
    if x is None:
        return chain(len(labels))
    state = _State(x, labels[x - 1], len(labels))
    for i, s in enumerate(labels[x:], x + 1):
        tr = state.trial(s)
        if i == len(labels):
            return tr[:2]
        state.advance(s, tr)
    return state.t, state.y


def invert(t):
    t = tuple(t)
    _need(len(t) >= 2 and bt_standard(t), "需要非平凡的标准表")
    labels = []
    for i, c in enumerate(t[1:], 1):
        _need(len(c) == 1 and c[0][0] == i - 1, "每列只向前一列付款一次")
        h = c[0][1]
        if h == price(2, i):
            labels.append(J2)
        elif not h:
            labels.append(words.BARE)
        elif h == price(1, i):
            labels.append(words.I)
        else:
            _need(
                len(h) == 1
                and len(h[0]) == 2
                and h[0][0] == (i, ())
                and not h[0][1][1],
                "高度不属于这组费用",
            )
            labels.append(h[0][1][0])
    z, y = pair(labels)
    _need(z == t and wy.standard(y), "列号或原生标准性不符")
    return y


def predict(y):
    """按有限主干界和各个后继费用的终结式定位。"""
    y = tuple(y)
    _need(len(y) > 1 and wy.standard(y), "需要非平凡标准 Y")
    for x in range(1, len(y) + 1):
        b, v = chain(x)
        if v == y:
            return b
        if v > y:
            break
    else:
        raise ValueError("未找到主干上界")
    for s in range(x, -3, -1):
        try:
            state = _State(x, s, x + 2 * len(y) + 2)
            if state.y <= y:
                break
        except (ValueError, IndexError, ArithmeticError, KeyError):
            continue
    else:
        raise ValueError("缺少起点")
    for _ in range(2 * len(y) + 1):
        if state.y == y:
            _need(invert(state.t) == y, "不能从所得父表复写")
            return state.t
        for s in (J2, *range(len(state.t), -3, -1)):
            try:
                trial = state.trial(s)
            except (ValueError, IndexError, KeyError, ArithmeticError):
                continue
            if trial[1] > y:
                continue
            if trial[1] == y:
                _need(invert(trial[0]) == y, "终点不符")
                return trial[0]
            state.advance(s, trial)
            break
        else:
            raise ValueError("找到的每个孩子都超过输入")
    raise ValueError("词长尝试范围内没有结束")
