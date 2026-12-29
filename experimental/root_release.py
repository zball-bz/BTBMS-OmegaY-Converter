"""从 M[n] 沿真实支走过有限内项的直接宿主特殊步。见 root_release.md。"""

from dataclasses import dataclass

from full import graft_y, strong
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import root_levels as lv
from . import root_reentry as re
from . import root_stack as stack
from . import root_tower as tw
from . import strong_crown as crown
from .high_roots import _need


def _lead(head):
    return tuple(((d, ()),) for d in head)


def _cost(v):
    return tuple(tuple((d, (1,) * len(t)) for d, t in r) for r in v)


def _at_rows(head, p, h):
    return _lead(head) + (tw._rows(p, h) if h else (p,))


def _primary(head, p, h):
    v = _at_rows(head, p, h)
    return lv.bt(v), lv.raw(_cost(v))


def _restore(head, s):
    # 非空引导层后面是在该层第一笔以前就变小的前段。
    p = s.prefix
    if s.end is None:
        b, y = _primary(head, p, s.live)
    else:
        _need(s.end >= 1, "中间项序号至少为一")
        top, u = _primary(head, p, (0,))
        b, v = _primary(head, p, ())
        for _ in range(s.end):
            b = re._graft(top, b)
        d, t = p[-1]
        if d and not t:
            y = re._iterate(u, v, s.end)
        else:
            a = wy.cut(u, check=False)[2]
            r = wy.root(wy.peak(lv._known(u)[0][a]))
            q = lv._enter(u, r)
            seed = lv._paid(q, r, d, (1,) * len(t), True) if t else lv._bare(q, r)
            y = re._iterate(u, seed, s.end - 1)
    for g, k in reversed(s.gates):
        top, u = _primary(head, p, g)
        for _ in range(k):
            b = re._graft(top, b)
        y = re._iterate(u, y, k)
    return b, y


def _mount(outer, b, y):
    for g, k in reversed(outer):
        port = stack.Stack(tuple((d,) for d in g))
        u = port.raw()
        for _ in range(k):
            b = port.graft_bt(b)
        step = u[-2] - 1
        y = tuple(d + i * step for i in range(k) for d in u[:-2]) + tuple(
            d + k * step for d in y
        )
    return b, y


def _remove(last):
    g, n = last[-1]
    return last[:-1] + (((g, n - 1),) if n > 1 else ()), g


def _paid(outer, head, row):
    _need(row, "末行未写入")
    d, v = row[-1]
    if v:
        return Run(outer, head, row)
    if len(row) == 1:
        return Run((), (), tw.Tower((), head + (d,), outer))
    return Run(outer, head, tw.Tower(row[:-1], (d,)))


def _release(outer, m):
    if not outer:
        return Run((), (), tw.Tower((), (), (), m))
    prior, g = _remove(outer)
    return _paid(prior, g[:-2], ((g[-2] - 1, lv.I * (m + 1)),))


def _arrive(outer, head, s):
    if s.end is None or head:
        return Run(outer, head, s)
    if not s.prefix:
        return _release(outer + s.gates, s.end)
    if not s.gates:
        if s.end == 0:
            return _release(outer, 0)
        if s.end == 1:
            return _paid(outer, (), s.prefix)
    return Run(outer, head, s)


@dataclass(frozen=True)
class Run:
    """用 start(n) 构造。outer 是等待的独立入口，head 是正在处理的单槽前层。"""

    outer: tuple
    head: tuple
    core: tw.Tower | tuple

    @property
    def status(self):
        if isinstance(self.core, tuple):
            return "repeat"
        if self.core.end is not None:
            return "terminal"
        if self.head and self.core.live == (0,):
            return "interval"
        return "live"

    def pair(self):
        if isinstance(self.core, tuple):
            rows = _lead(self.head) + (self.core,)
            b, y = lv.bt(rows), lv.raw(_cost(rows))
        elif self.head:
            b, y = _restore(self.head, self.core)
        else:
            b, y = self.core.bt(), self.core.raw()
        return _mount(self.outer, b, y)

    def bt(self):
        return self.pair()[0]

    def raw(self):
        return self.pair()[1]

    def y(self):
        z = self.raw()
        return (
            z
            if z[:3] == (1, 2, 3) or all(x == 1 for x in z)
            else crown.crown(z, check=False)
        )

    def step(self, n):
        """恰好一次真实 BT 下降。interval 状态应调用 between。"""
        _need(type(n) is int and n >= 0, "需要非负份数")
        if self.status == "live":
            return _arrive(self.outer, self.head, self.core.step(n))
        _need(self.status == "repeat", "已到边界，不再用 step")
        row = self.core
        d, v = row[-1]
        k = n + int(not self.head and len(row) == 1)
        r = row[:-1] + ((d, v[:-1]),) * k
        if r:
            return _paid(self.outer, self.head, r)
        return _paid(self.outer, self.head[:-1], ((self.head[-1] - 1, lv.I),))

    def between(self, n):
        """独立的中间项，严格位于相邻 BT 真支内。"""
        _need(
            self.status == "interval" and type(n) is int and n > 0,
            "需在 interval 给正整数",
        )
        return Run(self.outer, self.head, self.core.step(n))

    def path(self, choices):
        s = self
        for n in choices:
            s = s.step(n)
        return s

    def check(self, n, *, native=True):
        b, y = self.pair()
        if self.status == "interval":
            t = self.between(n)
            q, z = t.pair()
            _need(bt_step(b, n) < q < bt_step(b, n + 1), "开放处的 BT 界失败")
            _need(
                wy.step(y, n - 1, check=False) < z < wy.step(y, n + 1, check=False),
                "开放处的 Y 界失败",
            )
        else:
            t = self.step(n)
            q, z = t.pair()
            _need(bt_step(b, n) == q, "未取到真正的 BT 支")
            _need(
                (n < 3 or wy.step(y, n - 3, check=False) < z)
                and z < wy.step(y, n + 3, check=False),
                "Y 两支的比较失败",
            )
        if native:
            _need(
                bt_standard(q)
                and (
                    all(x == 1 for x in z)
                    or strong.standard(z)
                    or graft_y.thin_standard(z)
                ),
                "两侧原生标准性失败",
            )
        return t


def start(n):
    return Run((), (), tw.principal(n))


def _front(rows, y=False):
    r = rows[-1]
    _need(len(r) >= 2 and r[-1] == lv.ZERO, "需有末裸")
    idx = next(i for i, z in enumerate(rows) if len(z) > 1)
    head = tw._weights(rows[:idx], ())
    p = r[:-1]
    if y:
        _need(all(all(t == 1 for t in v) for d, v in p), "试读只取有限内项")
        p = tuple((d, lv.I * len(v)) for d, v in p)
    else:
        _need(all(not any(v) for d, v in p), "试读只取有限内项")
    _need(not head or p[0][0] < head[-1], "前段须为严格较低的首笔")
    return head, p


def _plain_rows(head, p, r):
    _need(r[: len(head)] == _lead(head), "前层不符")
    return tw._weights(r[len(head) :], p)


def _peel_bt(head, p, t):
    if not head:
        return tw.from_bt(p, t)
    g = []
    b = t
    while True:
        try:
            r = lv.read_bt(b)
        except (ValueError, IndexError):
            u, b = re.split_bt(b, _allow_closed=True)
            h = _plain_rows(head, p, lv.read_bt(u))
            if h == (0,):
                cap = lv.bt(_lead(head) + (p,))
                m = 1
                while b != cap:
                    b = re.ungraft_bt(u, b)
                    m += 1
                return tw.Tower(p, (), tuple(g), m)
            tw._push(g, h)
        else:
            return tw.Tower(p, _plain_rows(head, p, r), tuple(g))


def _peel_y(head, p, y):
    if not head:
        return tw.from_raw(p, y)
    q = _cost((p,))[0]
    g = []
    z = y
    u0 = _primary(head, p, (0,))[1]
    while z >= u0:
        try:
            r = lv.read_raw(z)
        except (ValueError, IndexError):
            for i in range(3, len(z)):
                top = z[:i] + (z[i] + 1,)
                try:
                    h = _plain_rows(head, q, lv.read_raw(top))
                    if len(h) < 2 or h[-1]:
                        continue
                    w = re.ungraft_y(top, z)
                    if not w < z:
                        continue
                except (ValueError, IndexError):
                    continue
                tw._push(g, h)
                z = w
                break
            else:
                raise ValueError("未找到开放的内层")
        else:
            return tw.Tower(p, _plain_rows(head, q, r), tuple(g))
    seed = _restore(head, tw.Tower(p, (), (), 1))[1]
    n = 1
    while z != seed:
        _need(z > seed, "入口以前没有下一份")
        z = re.ungraft_y(u0, z)
        n += 1
    return tw.Tower(p, (), tuple(g), n)


def _overlay_y(y):
    cur = []
    try:
        lv._read_y(y, _trace=cur)
    except (ValueError, IndexError):
        pass
    for i in range(2, len(y)):
        try:
            cur.append(lv.read_raw(y[:i] + (y[i] + 1,)))
        except (ValueError, IndexError):
            continue
    for r in dict.fromkeys(cur):
        try:
            head, p = _front(r, True)
            s = Run((), head, _peel_y(head, p, y))
            b, z = s.pair()
            if z == y:
                return b
        except (ValueError, IndexError):
            continue
    raise ValueError("不属于当前可识别的释放结果")


def _raw_b(t):
    if not t:
        return ()
    if not any(t):
        return (1,) * len(t)
    try:
        rows = lv.read_bt(t)
    except (ValueError, IndexError):
        u, _ = re.split_bt(t, _allow_closed=True)
        head, p = _front(lv.read_bt(u))
        s = Run((), head, _peel_bt(head, p, t))
        b, y = s.pair()
        _need(b == t, "释放语法不匹配")
        return y

    def child(v):
        _need(v < t, "内项未下降")
        return _normalized(_raw_b(v))

    return lv.raw(lv.rename(rows, child))


def _open(y):
    if not any(i > 1 for i in y) or y[:3] == (1, 2, 3):
        return y
    if 2 in y:
        return (1,) + y[y.index(2) :]
    return stack._unpack(y)


def _normalized(z):
    if not any(i > 1 for i in z) or z[:3] == (1, 2, 3):
        return z
    return crown.crown(z, check=False)


def _read_y(y):
    if not any(i > 1 for i in y):
        return lv.I * len(y)
    raw = _open(y)
    try:
        rows = lv.read_raw(raw)
    except (ValueError, IndexError):
        return _overlay_y(raw)

    def child(v):
        _need(v < y, "内项未下降")
        return _read_y(v)

    return lv.bt(lv.rename(rows, child))


def to_y(t, *, check=True):
    """读出原生释放区内的配对。无需给任何前缀及历史。"""
    if check:
        _need(bt_standard(t), "非 BT 标准项")
    z = _normalized(_raw_b(t))
    if check:
        _need(wy.standard(z) and _read_y(z) == t, "未通过 Y 或复写检查")
    return z


def to_bt(y, *, check=True):
    y = tuple(y)
    if check:
        _need(wy.standard(y), "非标准 Y")
    b = _read_y(y)
    if check:
        _need(bt_standard(b) and _normalized(_raw_b(b)) == y, "未通过 BT 或复写检查")
    return b
