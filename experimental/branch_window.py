"""两侧真取支任意交替。按路径长度压缩所有过宽间隔，保留整棵指定深度的相对次序。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from full import grade_order_y as yr
from full import grades as gr
from full import weak_y as w
from low.plain_y import _integer, _show_integer, parse_y, show_y

from . import grade_gap as gp
from . import grade_pair as pair
from . import record_family as rf
from .gap_family import _point


def branches(text):
    """B2/Y0/B3 表示 BT 第2支、Y 第0支、BT 第3支。"""
    route = []
    if not text.strip():
        return ()
    for a in text.replace(",", "/").split("/"):
        a = a.strip().upper()
        if (
            len(a) < 2
            or a[0] not in ("Y", "B")
            or not (a[1:].isdecimal() and a[1:].isascii())
        ):
            raise ValueError("支号用 B2/Y0/B3 的形式给出，从 0 起")
        route.append((a[0], _integer(a[1:])))
    return tuple(route)


def price(route):
    """返回同一路径全部前缀需要的宽度、阈值偏移。不计哨兵 1。"""
    s = "".join(t for t, _ in route)
    r = s.count("YB")
    q = r + int(s.endswith("Y"))
    return len(route) + r + q + 2, 2 + r


def sharp(depth):
    """通用深度 h 的最小充分宽度。固定 0、1，使用真实正费级。"""
    if type(depth) is not int or depth < 0:
        raise ValueError("深度必须为非负整数")
    return depth + 2, 2


def uniform(depth):
    if type(depth) is not int or depth < 0:
        raise ValueError("深度必须为非负整数")
    return 2 * depth + 2, 2 + depth // 2


def start(d):
    """端点 M 的第 d 支。"""
    if type(d) is not int or d < 0:
        raise ValueError("M 的支号须为非负整数")
    return ((), ((0, (d + 1, ())),))


@dataclass(frozen=True, slots=True)
class State:
    y: tuple
    b: tuple

    def step(self, side, n):
        if side == "B":
            t = gr.step(self.b, n)
            return State(pair.invert(t), t)
        if side == "Y":
            z = w.step(self.y, n)
            return State(z, pair.predict(z))
        raise ValueError("须指定 B 或 Y")

    def move(self, fn, *, check=False):
        v = pair.fill(yr.move(yr.encode(self.y), fn), check=check)
        t = gp.move_bt(self.b, fn)
        if check and pair.predict(v) != t:
            raise ArithmeticError("移动后的两侧不再配对")
        return State(v, t)

    def show(self):
        return dict(y=show_y(self.y), bt=gp.format_bt(self.b))


def trace(b, route):
    cur = State(pair.invert(b), b)
    yield cur
    for u, n in route:
        cur = cur.step(u, n)
        yield cur


def compress(b, width, offset):
    s = sorted({0} | set(gp.active(b)))
    phi = {0: 0}
    xs = []
    ks = []
    for p, q in pairwise(s):
        phi[q] = phi[p] + min(q - p, width)
        if q - p >= width:
            xs.append(q - p - width)
            ks.append(phi[p] + offset)
    return gp.move_bt(b, phi.__getitem__), tuple(ks), tuple(xs)


@dataclass(frozen=True, slots=True)
class Window:
    route: tuple
    states: tuple
    thresholds: tuple
    width: int

    @classmethod
    def build(cls, b, route, *, depth=None, direct=True):
        route = tuple(route)
        if depth is not None and len(route) > depth:
            raise ValueError("路径比指定树深")
        if direct:
            width, offset = sharp(len(route) if depth is None else depth)
        else:
            width, offset = price(route) if depth is None else uniform(depth)
        t, k, x = compress(b, width, offset)
        return cls(route, tuple(trace(t, route)), k, width), x

    def shift(self, x):
        return gp.expand(tuple(zip(self.thresholds, _point(x, len(self.thresholds)))))

    def evaluate(self, x, *, check=True):
        x = _point(x, len(self.thresholds))
        if not any(x):
            return self.states
        fn = self.shift(x)
        result = []
        for i, v in enumerate(self.states):
            z = v.move(fn, check=check)
            if i and check:
                side, n = self.route[i - 1]
                if (
                    side == "B"
                    and gr.step(result[-1].b, n) != z.b
                    or side == "Y"
                    and w.step(result[-1].y, n) != z.y
                ):
                    raise ArithmeticError(("取支与重标交换失败", i, side, n))
            result.append(z)
        return tuple(result)

    def polynomial(self, index=-1):
        """取任意一道配对的 Y 各数多项式。不用于分解原输入。"""
        v = self.states[index]
        r = yr.encode(v.y)
        return rf.sparse(
            len(r),
            len(self.thresholds),
            lambda x: yr.restore(yr.move(r, self.shift(x)), check=False),
        )

    def bt_formula(self, index=-1):
        v = self.states[index]
        return rf.symbolic_bt(rf.Family(yr.encode(v.y), v.b, self.thresholds))


def certificate(first, second):
    """判定两组完整路径结果是否相差同一个单阶提高。返回全部可选 k 或空元组。"""
    if len(first) != len(second) or not first:
        raise ValueError("需要同长的两个非空序列")
    low = 2
    high = max(gp.b_levels(first[0].b))
    for a, b in zip(first, second):
        for old, new in (
            (sorted(gp.b_levels(a.b)), sorted(gp.b_levels(b.b))),
            (yr.slots(yr.encode(a.y)), yr.slots(yr.encode(b.y))),
        ):
            if len(old) != len(new):
                return ()
            for t, u in zip(old, new):
                if u == t:
                    low = max(low, t + 1)
                elif u == t + 1:
                    high = min(high, t)
                else:
                    return ()
        if low > high:
            return ()
    if any(a.move(lambda t: t + int(t >= low)) != b for a, b in zip(first, second)):
        return ()
    return tuple(range(low, high + 1))


def least(route):
    """从 M 的第几支起，这一路径的全部前缀均可统一平移，且保留 0、1？"""
    route = tuple(route)
    max_d = price(route)[0] - 1
    a = tuple(trace(start(1), route))
    for d in range(1, max_d + 1):
        b = tuple(trace(start(d + 1), route))
        ks = certificate(a, b)
        if ks:
            return d, ks, a
        a = b
    raise ArithmeticError("超过了统一平移界")


def report(mode, text, *, polynomial=False):
    head, _, tail = text.partition("/")
    path = branches(tail)
    if mode == "orbit":
        u = head.strip()
        if not (u.isdecimal() and u.isascii()):
            raise ValueError("第一个参数是 M 的支号，如 100/B1/Y0")
        b = start(_integer(u))
    elif mode == "orbit-bt":
        b = gp.parse_bt(head)
    elif mode == "orbit-y":
        b = pair.predict(parse_y(head))
    else:
        raise ValueError("选择 orbit、orbit-bt 或 orbit-y")
    f, x = Window.build(b, path)
    values = f.evaluate(x)
    if values[0].b != b:
        raise ArithmeticError("起点未恢复")
    result = []
    rows = []
    for i, a in enumerate(values):
        tag = "起点" if not i else path[i - 1][0] + _show_integer(path[i - 1][1])
        h = a.show()
        rows.append(dict(step=tag, **h))
        result.append(tag + "  " + h["y"] + "  ↔  " + h["bt"])
    if x:
        result.append("末项 BT 通式  " + f.bt_formula())
        result.append(
            "参数  "
            + ", ".join("x%d=%s" % (i, _show_integer(e)) for i, e in enumerate(x, 1))
        )
    data = dict(
        mode=mode,
        proof_status="draft",
        proof="experimental/branch_window.md",
        roundtrip=True,
        exact=False,
        status="按每步指定的一侧取原生支，逐步换算和回读，证明稿待复核",
        notation="支号从 0 起。B 在 BT 侧取支，Y 在 ω-Y 侧取支。",
        width=f.width,
        parameters=x,
        thresholds=f.thresholds,
        path=rows,
        base=f.states[0].show(),
        bt_formula=f.bt_formula(),
        **values[-1].show(),
    )
    if polynomial:
        p = f.polynomial()
        if p(x) != values[-1].y:
            raise ArithmeticError("末项多项式校验失败")
        data.update(
            terms=[dict(index=a, coefficients=v) for a, v in p.terms],
            degrees=p.degrees(),
        )
        result.append("末项 Y 通式（C 为二项式系数）\n" + rf.show_polynomial(p))
    data["result"] = "\n".join(result)
    return data
