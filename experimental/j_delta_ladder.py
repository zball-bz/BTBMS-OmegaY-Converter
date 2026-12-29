"""一枚双宿主的所有正份。见 j_delta_ladder.md。"""

from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_nested_names as charged
from . import j_open_trees as trees
from . import j_recursive_names as recursive
from . import j_unary as unary
from .j_exterior import _mixed, _path
from .j_named_child import _role
from .reverse_open import _need


def _route(t):
    """沿着唯一的带价名进入最深的正纯双宿主串。"""
    x = len(t) - 1
    p, h = t[-1][0]
    path = _path(t)
    stack = []
    while h:
        d = len(h)
        _need(all(c == ((x, ()), (x, ())) for c in h[:-1]), "本层有多列非双宿主")
        if h[-1] == ((x, ()), (x, ())):
            return stack, x, p, d
        c = h[-1]
        _need(len(c) == 2 and c[0] == (x, ()) and c[-1][1], "需单一的带价名")
        p, h = c[-1]
        _need(p in path, "所嵌的名越过付款父")
        path = path[: path.index(p) + 1]
        stack.append((d, p))
        x += d
    raise ValueError("末段为空")


def tower(t, r):
    _need(type(r) is int and r >= 0, "套层数须为非负整数")
    stack, x, p, d = _route(t)
    h = ()
    for z in range(x + (r - 1) * d, x - 1, -d):
        h = (((z, ()), (z, ())),) * (d - 1) + (((z, ()), (p, h)),)
    for e, q in reversed(stack):
        x -= e
        h = (((x, ()), (x, ())),) * (e - 1) + (((x, ()), (q, h)),)
    return t[:-1] + (((t[-1][0][0], h),),)


@dataclass(frozen=True)
class Entry:
    t: tuple
    raw: tuple
    a: int
    b: int
    finish: int
    tail: tuple

    @property
    def width(self):
        return self.a + 2 * self.b

    def branch(self, n):
        _need(type(n) is int and n >= 0, "份数须为非负")
        return self.raw[:-4] + tuple(
            k + j * self.width for j in range(n + 1) for k in self.raw[-4:-1]
        )

    def word(self, n):
        left = self.branch(n)
        return left + (left[-1] + self.finish,) + self.tail

    def cuts(self, n):
        """给出由三次截尾、末数降低和真步构成的原始词严格上界证书。"""
        prefix = self.branch(n)
        goal = self.word(n)
        hi = self.branch(n + 1)
        out = []
        for count in (2, 1, 2):
            k = len(prefix)
            lowered = prefix + (goal[k] + 1,)
            _need(hi[:k] == prefix and hi[k] >= lowered[-1], "所需的截词超出上界")
            reached = wy.step(lowered, count, check=False)
            _need(reached[: k + 1] == goal[: k + 1], "首缝不符")
            out.append((lowered, count, reached[: k + 2]))
            prefix = goal[: k + 1]
            hi = reached
        _need(
            hi[: len(prefix)] == prefix and hi[len(prefix)] >= goal[-1],
            "最末一项无法降低到目标",
        )
        return tuple(out)

    def compare(self, n):
        g = tower(self.t, n + 2)
        _need(
            bt_step(self.t, n + 1) < g <= bt_step(self.t, n + 2) and bt_standard(g),
            "同名套层未夹在相邻支",
        )
        lo = self.branch(n)
        hi = self.branch(n + 1)
        _need(
            lo == wy.step(self.raw, n, check=False)
            and hi == wy.step(self.raw, n + 1, check=False),
            "三列算式不符",
        )
        w = self.word(n)
        self.cuts(n)
        R = normalize(w)
        _need(recursive.invert(g) == R, "递归写法不符")
        _need(normalize(lo) < R < normalize(hi), "相邻支比较不符")
        return g, normalize(lo), R, normalize(hi)


def _input(t):
    stack, x, p, d = _route(t)
    path = _path(t)
    x = len(t) - 1
    e, q = stack[0] if stack else (d, p)
    head = t[:-1] + (((t[-1][0][0], trees.height(x, e, q)),),)
    state = deepcopy(charged._start(head))
    state.ids = path
    i = path.index(q)
    peak = max(trees.key(j, c[0][1])[2] for j, c in enumerate(head[1:], 1)) + ((),)
    if stack:
        for level, nxt in stack[1:] + [(d, p)]:
            r = path.index(nxt)
            recursive._open(state, i, level, r, peak)
            i = r
    return state, i, p, d


@lru_cache(maxsize=4096)
def certify(t):
    _need(
        len(t) > 1 and all(len(c) == 1 for c in t[1:]) and bt_standard(t),
        "需要单根、单槽的真标准表",
    )
    state, i, p, d = _input(t)
    W = state.W
    _need(len(W) >= 6, "缺少双宿主入口")
    raw = _mixed(W[:-2], len(W) - 4)
    _need(normalize(raw) == recursive.invert(t), "提升入口和双宿主的终结不一致")
    R = wy.rows(raw, check=False)
    x = len(W) - 4
    j = W[x][-1][1]
    j0 = W[x][0][1]
    g = W[x][-1][0]
    r = wy.root(g)
    _need(
        g == unary._at(r, d) and 0 < r <= j < x and state.live[i] == j,
        "不是当前旧名上目标次数的自由标",
    )
    _need(
        j <= j0
        and all(u == j for _, u in W[x][1:])
        and all(u == x for _, u in W[x + 1])
        and W[x + 1][-1][0] == g,
        "不是两枚同标直付",
    )
    _need(W[x + 2] == ((W[x + 1][0][0], x + 1),) + W[x + 1][1:], "缺少相应副列")
    low = W[x][0][0]
    _need(
        low == unary._at(0)
        and len(R[-1]) == 2
        and R[-1] == ((low, x + 2), (W[x][1][0], x)),
        "不是标准的两行收尾",
    )
    _need(W[-1] == ((low, x + 2), W[x][1]), "未从原名开始混合点")
    inner = (d, i + 1 + max(state.book))
    _need(
        _role(W, len(W) - 1, r) <= d
        and recursive._select(state, i, inner) == r
        and recursive._select(state, i, (d, i)) == r,
        "旧名的两种价格没有共用目标锚",
    )
    old = state.original[i]
    target = old if old <= r else max(old, state._root(i, (d, i)))
    z = max(target, r)
    _need(z <= j, "终结入口过晚")
    a = raw[x] - raw[j0]
    b = raw[x + 1] - raw[x]
    _need(
        b > a and raw[x + 2] == raw[x] + 2 * b and raw[x + 3] == raw[x + 2] + a + 1,
        "第一块的差分条件不符",
    )
    end = recursive._last(state, state.ids, i, (d, p, ()))
    _need(len(end) == len(raw) + 3 and end[:-4] == raw[:-1], "最短的双层终结不合形状")
    finish = end[-4] - raw[-2]
    tail = end[-3:]
    a0 = tail[0] - raw[z]
    _need(
        0 < finish < a
        and 0 < a0
        and tail[1] == tail[0] + a0
        and 0 < tail[-1] - tail[-2] <= a0,
        "终结值超出区间",
    )
    proof = Entry(t, raw, a, b, finish, tail)
    _need(
        tail[0] <= raw[x] and raw[x + 1] > tail[1] and raw[x + 2] + finish > tail[0],
        "循环未越过终结段",
    )
    _need(len(proof.cuts(0)) == 3, "最短下降路径不成立")
    return proof
