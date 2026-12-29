"""在 J₂ 主干之后连续换早名。任意位置可为零。见 j_power_path.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_name_path as path
from . import j_two_names as double
from .chain_probe import _direct
from .j_exterior import _copy_once, _mixed
from .j_grade_names import _crop
from .j_named_forest import _transport
from .reverse_open import _need


class _State:
    def __init__(self, x, q):
        b = path._chain(x)
        self.t, self.y = names.pair(b, (1,), q)
        if q or x == 1:
            pos, (self.W, self.u, self.a), _ = double._positions(b, (1,), q)
            self.original = pos
            self.live = pos.copy()
            self.live[0] = self.a + (x + 2 if q else 0)
        else:
            u, pos = names._locate(b)
            width = len(u) - 2
            g = wy.extend((), 1, 1)
            self.W = _crop(
                wy.step(u, 1, check=False),
                wy.extend(g, 1 + width, 0),
                wy.extend((), 1 + width, 0),
            )
            self.a = 1
            self.u = len(self.W) - 1
            self.live = {p: r + width for p, r in pos.items()}
            self.live[x] = self.u
            self.original = {**self.live, 0: 1}
        self.limits = {self.a: q}

    def _open(self, s, *, terminal=False):
        W, u = self.W.copy(), self.u
        dest = self.original[s] if terminal and s == 0 else self.live[s]
        for h, _ in W[u]:
            r = wy.root(h)
            if (
                len(h) != 2
                or wy.degree(h)
                or r < self.a
                or r not in self.limits
                or s > self.limits[r]
            ):
                continue
            g = wy.extend((), r, 1)
            if dest <= r:
                _direct(W, u, h)
                _direct(W, r, g)
                return W
            eta = next(
                (
                    v
                    for v, _ in W[u]
                    if v[:-2] == g[:-1] and not wy.degree(v) and wy.root(v) >= dest
                ),
                None,
            )
            if eta is not None:
                _direct(W, u, eta)
                _direct(W, wy.root(eta), g)
                return W
            if any(v == g for v, _ in W[u]):
                _direct(W, u, g)
                return W
        _direct(W, u, wy.extend((), u, 1))
        return W

    def trial(self, s):
        t = double._add(self.t, s)
        _need(bt_standard(t), "该名在此处不标准")
        W = self._open(s, terminal=True)
        y = normalize(_mixed(W.copy(), self.original[s]))
        _need(wy.standard(y), "没有生成标准 Y")
        return t, y, W

    def _move(self, r, d):
        for p in self.live:
            if self.live[p] >= r:
                self.live[p] += d
            if self.original[p] > r:
                self.original[p] += d

    def advance(self, s, trial):
        t, y, W = trial
        if s == 0:
            W = self._open(s)
        dest = self.live[s]
        g = W[-1][-1][0]
        r = wy.root(g)
        exposed = dest > r and W[-2] and W[-2][-1][0] == wy.extend(g, dest, 0)
        low = dest <= r and W[-2] and W[-2][-1][0] == wy.extend((), r, 0)
        cap = self.limits.get(r, s)
        self.limits = {i: q for i, q in self.limits.items() if i <= r}
        self.limits[r] = s
        old_len = len(self.W)
        bare = None
        if low and dest < r and s < cap:
            stop = len(W) - 2
            parent = W[-2][0][1]
            _mixed(W, dest)
            m = len(W)
            W.append(W[-2][:-1])
            W = list(_transport(W, r, m, stop))
            _direct(W, parent + m - r, wy.extend((), r, 0))
            self._move(r, m - r)
        elif exposed or low:
            W.pop()
        else:
            if s == len(self.t) - 1 and dest < r:
                dest = r
            _mixed(W, dest)
            a = wy.root(W[-1][1][0])
            try:
                z, d = _copy_once(W.copy(), a)
                W = list(wy.rows(z, check=False))
                self._move(a, d)
                self.limits = {
                    i + d if i >= a else i: q for i, q in self.limits.items()
                }
                a += d
            except ValueError:
                a = next(
                    (wy.root(h) for h, _ in W[-3] if len(h) == 2 and wy.root(h) > a), a
                )
            bare = (tuple(W), len(W) - 3)
            W.append(W[-2][:-1])
            self.a = a
        _need(len(W) > old_len, "换名后未得到更长的实前缀")
        self.W = W
        self.u = len(W) - 1
        self.original[len(self.t)] = self.live[len(self.t)] = self.u
        self.bare = bare or (tuple(W), self.u)
        self.t, self.y = t, y


def pair(x, labels):
    """前 x−1 列组成 J₂ 主干，第 x 列开始逐列给出旧名。"""
    labels = tuple(labels)
    _need(
        type(x) is int
        and x >= 1
        and labels
        and all(type(s) is int and 0 <= s < x + i for i, s in enumerate(labels)),
        "各次旧名须为非负且早于相应宿主",
    )
    state = _State(x, labels[0])
    for i, s in enumerate(labels[1:], 1):
        candidate = state.trial(s)
        if i + 1 == len(labels):
            return candidate[:2]
        state.advance(s, candidate)
    return state.t, state.y


def invert(t):
    t = tuple(t)
    _need(len(t) > 1 and bt_standard(t), "需要标准的单根表")
    x = next(
        (i for i, c in enumerate(t[1:], 1) if c != ((i - 1, path.price(2, i)),)), None
    )
    _need(x is not None and x >= 1, "没有正确的主干")
    labels = []
    for c in t[x:]:
        _need(
            len(c) == 1 and len(c[0][1]) == 1 and len(c[0][1][0]) == 2, "后段须为早名链"
        )
        labels.append(c[0][1][0][1][0])
    z, y = pair(x, labels)
    _need(z == t, "后段没有原样复写")
    return y


def predict(y):
    """从主干位置读出 x，按早名大小选最晚的未越界分支，最后要求逐词复写。"""
    y = tuple(y)
    _need(len(y) > 5 and wy.standard(y), "需要有主干的标准 Y")
    i = y.index(2, 1)
    x = 1 if y[:4] == (1, 3, 4, 2) else y.index(5, i + 1) - i - 2
    _need(x >= 1, "主干太短")
    state = None
    for q in range(x - 1, -1, -1):
        z = _State(x, q)
        if z.y <= y:
            state = z
            break
    _need(state is not None, "没有主干入口")
    while state.y != y:
        _need(len(state.W) < len(y), "实前缀超过输入")
        for s in range(len(state.t) - 1, -1, -1):
            try:
                trial = state.trial(s)
            except (ValueError, IndexError, KeyError, ArithmeticError):
                continue
            if trial[1] > y:
                continue
            if trial[1] == y:
                _need(invert(trial[0]) == y, "未通过回写")
                return trial[0]
            state.advance(s, trial)
            break
        else:
            raise ValueError("没有未越界的后继名字")
    return state.t
