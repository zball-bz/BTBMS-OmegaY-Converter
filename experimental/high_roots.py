"""无界根部的 C_d 与 L_d 树。见 high_roots.md。"""

from dataclasses import dataclass
from functools import lru_cache

from .root_matrix import decode

_BASE = ((-1, ()), (0, ()))


def _need(flag, message):
    if not flag:
        raise ValueError(message)


def _turn(rows, J, d):
    if len(rows) == 2:
        return rows, J
    m = len(rows)
    shift = m - 1
    new = (1, 1, d)
    out = list(rows)
    out.append((1, (new,)))
    for p, edges in rows[2:-1]:
        out.append(
            (p + shift, (new,) + tuple((q + shift, r + shift, k) for q, r, k in edges))
        )
    return tuple(out), (1,) + tuple(q + shift for q in J)


def _start(scene, d, r, top=False):
    rows, J = _turn(*scene, d)
    out = list(rows)
    prices = tuple((j, 1, d) for j in J)
    for _ in range(r):
        x = len(out)
        high = prices + ((x, 1, d),)
        out.extend(((x - 1, prices), (x, high), (x + 1, high)))
    payout = J + (x,) if top else J
    out.append((x + 2, tuple((j, 1, 0) for j in payout)))
    return tuple(out), J


@lru_cache(maxsize=512)
def _scene(path):
    scene = _BASE, (1,)
    for d, r in path:
        scene = _start(scene, d, r)
    return scene


def _close(raw):
    if len(raw) == 2:
        return raw
    m = raw[2]
    k = m - 2
    if len(raw) == 3:
        return (1, k)
    if raw[3] == 2 * m - 2:
        return (1, k, k + 1) + raw[1:]
    a = raw[3] - m
    return (1, k, a, a + 1) + raw[1:]


def _open(y):
    y = tuple(y)
    if y == (1, 2):
        return y
    _need(len(y) >= 2 and y[0] == 1 and y[1] >= 3, "不在高位根部语法内")
    if len(y) == 2:
        return (1, 2, y[1] + 2)
    _need(2 in y, "缺少复原根 2")
    raw = (1,) + y[y.index(2) :]
    _need(len(raw) >= 4 and _close(raw) == y, "标准词的首段不符")
    return raw


def _push(path, d, r=1):
    if path and d == path[-1][0]:
        return path[:-1] + ((d, path[-1][1] + r),)
    return path + ((d, r),)


def _pop(path):
    d, r = path[-1]
    before = path[:-1] + (((d, r - 1),) if r > 1 else ())
    return before, d


@dataclass(frozen=True)
class Root:
    runs: tuple
    tail: int

    def __post_init__(self):
        _need(type(self.tail) is int and self.tail >= 0, "末次数不得小于零")
        _need(
            isinstance(self.runs, tuple)
            and all(
                type(d) is type(r) is int and d >= 1 and r >= 1 for d, r in self.runs
            ),
            "次数和次数内的份数须为正数",
        )
        items = (self.tail,) + tuple(d for d, _ in reversed(self.runs))
        _need(all(a < b for a, b in zip(items, items[1:])), "每个合并组都应严格降次")

    @property
    def tip(self):
        return self.tail or (self.runs[-1][0] if self.runs else 0)

    @property
    def cap(self):
        return self.runs[0][0] if self.runs else self.tail

    @property
    def label(self):
        return tuple((d, r) for d, r in self.runs)

    def expand(self, n):
        _need(self.tail > 0 and type(n) is int and n >= 0, "需要末双宿主及非负份数")
        extra = ((self.tail, n),) if n else ()
        return Root(self.runs + extra, self.tail - 1)

    def bare_predecessor(self):
        _need(not self.tail and self.runs, "需要末裸 0")
        earlier, d = _pop(self.runs)
        return Root(earlier, d - 1)

    def wrap(self, h=()):
        """在最深的 C 上附高度 h。"""
        host = 1 + sum(d * r for d, r in self.runs)
        for d, r in reversed(self.runs):
            for _ in range(r):
                host -= d
                h = (((host, ()),) * 2,) * (d - 1) + (((host, ()), (0, h)),)
        return ((), ((0, h),))

    def bt(self):
        host = 1 + sum(d * r for d, r in self.runs)
        return self.wrap((((host, ()),) * 2,) * self.tail)

    def portal(self):
        _need(not self.tail and self.runs, "需要以旧 0 名结束的路径")
        path, d = _pop(self.runs)
        return decode(_scene(path)[0]), d + 4

    def raw(self):
        if self.tail:
            return decode(_start(_scene(self.runs), self.tail, 1, True)[0])
        if not self.runs:
            return (1, 2)
        prefix, m = self.portal()
        return prefix + (m, 2 * m - 2, 2 * m)

    def y(self):
        return _close(self.raw())

    def branch(self, n):
        """末双宿主的原始 Y 真支，可直接使用任意大次数。"""
        _need(self.tail and type(n) is int and n >= 0, "需要末双宿主及非负份数")
        y = self.raw()
        a, b, c, w = y[-4:]
        inc = w - 1 - a
        return y[:-4] + tuple(q + j * inc for j in range(n + 1) for q in (a, b, c))

    def bracket(self, n):
        _need(self.tail and type(n) is int and n >= 1, "只取正份")
        child = self.expand(n)
        m = n - int(self.tail == 1)
        hi = self.branch(m)
        lo = self.branch(m - 1) if m else self.expand(0).raw()
        z = child.raw()
        _need(lo < z < hi, "相邻支没有严格包夹")
        return lo, z, hi


def start(n, branches=()):
    """从 M[n] 出发。它带 n+1 枚双宿主。"""
    _need(type(n) is int and n >= 0, "需要非负 n")
    q = Root((), n + 1)
    for r in branches:
        q = q.expand(r)
    return q


def _split_bt(t):
    _need(
        len(t) == 2 and not t[0] and len(t[1]) == 1 and t[1][0][0] == 0,
        "不是两列单槽表",
    )
    H = t[1][0][1]
    path = ()
    x = 1
    while H:
        j = 0
        while j < len(H) and H[j] == ((x, ()),) * 2:
            j += 1
        if j == len(H):
            return Root(path, j), None
        c = H[j]
        _need(c and c[0] == (x, ()), "非预期的主列")
        d = j + 1
        path = _push(path, d)
        if len(c) == 1:
            return Root(path, 0), (x, d, H[j:])
        _need(j + 1 == len(H) and len(c) == 2 and c[1][0] == 0, "只允许一枚旧根")
        H = c[1][1]
        x += d
    return Root(path, 0), None


def _split_y(raw):
    if raw == (1, 2):
        return Root((), 0), None
    path = ()
    scene = _BASE, (1,)
    while True:
        cut = len(scene[0])
        _need(cut < len(raw), "末入口不完整")
        m = raw[cut]
        d = m - 4
        _need(d >= 1 and (not path or d <= path[-1][0]), "旧根的入口次数不合形状")
        if cut + 1 == len(raw) or raw[cut + 1] == 2 * m - 2:
            q = Root(_push(path, d), 0)
            if raw[cut:] == (m, 2 * m - 2, 2 * m):
                return q, None
            return q, raw[cut + 1 :]
        _need(not path or d < path[-1][0], "同次组尚未合并")
        top = decode(_start(scene, d, 1, True)[0])
        if raw == top:
            return Root(path, d), None
        base = decode(_start(scene, d, 1)[0])
        k = len(top) - 4
        _need(raw[:k] == top[:k], "副本前缀不符")
        delta = top[-1] - 1 - top[-4]
        r = 0
        while raw[k + 3 * r : k + 3 * r + 3] == tuple(
            v + r * delta for v in top[-4:-1]
        ):
            r += 1
        _need(
            r and raw[k + 3 * r : k + 3 * r + 1] == (base[-1] + (r - 1) * delta,),
            "三列循环没有终结标",
        )
        path = _push(path, d, r)
        scene = _start(scene, d, r)


def from_bt(b):
    q, extra = _split_bt(b)
    _need(extra is None, "带有独立内段")
    return q


def from_y(y, *, relative=False):
    raw = tuple(y) if relative else _open(y)
    q, extra = _split_y(raw)
    _need(extra is None and q.raw() == raw, "不在根部主干")
    return q


def to_bt(y):
    return from_y(y).bt()


def to_y(t):
    return from_bt(t).y()
