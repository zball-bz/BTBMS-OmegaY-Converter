"""倍增族和同一个端点两侧的每一支。按原串恢复参数，允许不展开指数长的 BT。

见 bell_family.md、graded_bell.md 和 graded_bell_zero.md。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations_with_replacement

from full.chain_mass import act, inverse, weight
from low.native_bt import parse_bt, show_bt
from low.plain_y import _integer, _show_integer, parse_y, show_y

from . import graded_bell as g
from . import graded_bell_zero as z


def _degrees(crown):
    """对角质量码的首次数就是第二个数减 2。逐次撤掉一层单位下三角阵。"""
    deg = []
    while len(crown) > 1:
        a = crown[1] - 2
        if crown[0] != 1 or a < 1 or (deg and deg[-1] < a):
            raise ValueError("所给前缀不是非增正对角串")
        if a == 1:
            # 余下只能全是 1。完整性由稍后的原词重算检验。
            deg.extend([1] * (len(crown) - 1))
            break
        deg.append(a)
        crown = act(inverse(weight(len(crown), a)), crown)[1:]
    return tuple(deg)


def _zero_length(d, first):
    if first > 1:
        return 10 * d + 9
    return 11 if d == 1 else 10 * d + 5


@dataclass(frozen=True, slots=True)
class Point:
    levels: tuple[int, ...]
    kind: str = "base"
    step: int = 0

    def __post_init__(self):
        if not isinstance(self.levels, tuple) or any(
            type(n) is not int for n in self.levels
        ):
            raise TypeError("次数使用整数元组")
        g.indices(self.levels)
        if self.kind not in ("base", "top", "y", "bt"):
            raise ValueError("未知的端点或支号类型")
        if (
            type(self.step) is not int
            or self.step < 0
            or (self.kind in ("top", "base") and self.step)
        ):
            raise ValueError("只有 y 和 bt 两种支点可使用非负支号")

    @property
    def columns(self):
        return 5 << (len(self.levels) - 1)

    def descriptor(self):
        tail = self.kind + (f"/{self.step}" if self.kind in ("bt", "y") else "")
        return "Bell[" + ",".join(map(_show_integer, self.levels)) + "]/" + tail

    @classmethod
    def parse(cls, text):
        s = re.sub(r"\s", "", text.replace("，", ","))
        s = re.sub(r"^Bell\[([0-9,]+)\](?=/|$)", r"\1", s)
        head, *args = s.split("/")
        if not re.fullmatch(r"[0-9]+(?:,[0-9]+)*", head):
            raise ValueError("应给出非增正次数，例如 3,2,1/bt/2")
        ns = tuple(map(_integer, head.split(",")))
        if not args or args in (["base"], ["top"]):
            return cls(ns, args[0] if args else "base")
        if (
            len(args) == 2
            and args[0] in ("y", "bt")
            and re.fullmatch(r"[0-9]+", args[1])
        ):
            return cls(ns, args[0], int(args[1]))
        raise ValueError("允许 /base、/top、/bt/支号、/y/支号")

    def y(self):
        if self.kind in ("base", "top"):
            return g.y_word(self.levels, (1,) if self.kind == "base" else "*")
        return z.y_branch(self.levels, self.step, bt=self.kind == "bt")

    def bt(self):
        if self.kind in ("base", "top"):
            return tuple(g.blocks(self.levels, ((),) if self.kind == "base" else "*"))
        return z.bt_branch(self.levels, self.step, bt=self.kind == "bt")

    def block(self, k):
        """取第 k 个五列组。多次重挂时只有最后一组的末列要写出内嵌森林。"""
        if not 0 <= k < self.columns // 5:
            raise ValueError("组号越界")
        if k + 1 < self.columns // 5 or self.kind == "base":
            return g.block(self.levels, k)
        if self.kind == "top":
            return g.block(self.levels, k, "*")
        if self.step:
            tail = z.bt_branch(self.levels, self.step - 1, bt=self.kind == "bt")
        else:
            tail = () if self.kind == "bt" else ((), ())
        return g.block(self.levels, k, tail)

    @classmethod
    def from_y(cls, y):
        """通过冠长、读数矩阵和整词复算确定唯一的支或端点。"""
        y = tuple(y)
        if (
            not y
            or y[0] != 1
            or 2 not in y
            or any(type(v) is not int or v < 1 for v in y)
        ):
            raise ValueError("需要倍增族的普通 Y 词")
        d = y.index(2) - 2
        if d < 1 or len(y) < 6 * d + 5 or y[d + 1] != y[d] + 1:
            raise ValueError("未找到倍增族的冠")
        ns = _degrees(y[: d + 1])
        stride = 5 * d + 5
        options = []
        for kind, length in (("base", 6 * d + 6), ("top", 6 * d + 8)):
            if length == len(y):
                options.append(cls(ns, kind))
        for kind, length in (("y", 6 * d + 7), ("bt", _zero_length(d, ns[0]))):
            m, r = divmod(len(y) - length, stride)
            if not r and m >= 0:
                options.append(cls(ns, kind, m))
        for p in options:
            if p.y() == y:
                return p
        raise ValueError("此词不在倍增族四种指定形式内")

    @classmethod
    def from_bt(cls, t):
        """列数和首实列给出次数串。沿末路读嵌套，重新写表以核查所有位置。"""
        t = tuple(t)
        size = len(t)
        m, k = divmod(size, 5)
        if not m or k or m & (m - 1) or t[0] or not t[-1]:
            raise ValueError("不是倍增族的 BT 表")
        d = m.bit_length()
        if len(t[1]) < d:
            raise ValueError("首实列过短")
        ns = g.indices(tuple(len(h) for _, h in t[1][:d]))
        last = t[-1]
        j = 0
        while True:
            if not last:
                raise ValueError("缺少终末槽")
            a = last[-1][1]
            for n in ns[:0:-1]:
                if len(a) != n or not a[-1]:
                    raise ValueError("终末内价的次数不符")
                a = a[-1][-1][1]
            if len(a) < ns[0] - 1:
                raise ValueError("终末内价过短")
            ln = len(a) - ns[0] + 1
            if ln == size:
                last = a[-1]
                j += 1
                continue
            if not ln:
                out = cls(ns, "bt", j)
            elif ln == 2:
                out = cls(ns, "y", j)
            elif ln == 1 and not j:
                out = cls(ns, "top" if len(a[-1]) == 2 else "base")
            else:
                raise ValueError("未知的末价或多重标记")
            break
        if out.bt() != t:
            raise ValueError("整表与按次数、层数恢复的倍增族不符")
        return out


def report(mode, text, compact=False):
    raw = None
    coded = False
    if mode == "bell-bt":
        coded = text.lstrip().startswith("Bell[")
        if coded:
            p = Point.parse(text)
        else:
            raw = parse_bt(text)
            p = Point.from_bt(raw)
    elif mode == "bell-y":
        p = Point.from_y(parse_y(text))
    elif mode == "bell":
        p = Point.parse(text)
    else:
        raise ValueError("需用 bell、bell-y 或 bell-bt")
    term = p.y()
    if Point.from_y(term) != p or Point.parse(p.descriptor()) != p:
        raise ArithmeticError("参数重读失败")
    typ = "实表"
    if compact or coded:
        b = p.descriptor()
        typ = "公式"
    else:
        if raw is None:
            raw = p.bt()
            if Point.from_bt(raw) != p:
                raise ArithmeticError("BT 实表重读失败")
        b = show_bt(raw)
    y = show_y(term)
    out = dict(
        mode=mode,
        exact=False,
        proof="experimental/graded_bell_zero.md",
        status="倍增族双向公式，纸面证明稿待复核",
        levels=p.levels,
        kind=p.kind,
        step=p.step if p.kind in ("bt", "y") else None,
        columns=p.columns,
        descriptor=p.descriptor(),
        y=y,
        bt=b,
        bt_form=typ,
        roundtrip=True,
        result=f"{y}  ↔  {b}",
    )
    if typ == "公式":
        out["notation"] = (
            f"Bell 是本族的精确参数式。外列数为 {p.columns}，已核对原词与参数往返，未展开输出表。"
        )
    return out


def audit(max_degree=4, max_depth=4, count=2):
    n = 0
    for d in range(1, max_depth + 1):
        for rev in combinations_with_replacement(range(1, max_degree + 1), d):
            ns = rev[::-1]
            for x in [Point(ns), Point(ns, "top")] + [
                Point(ns, k, j) for j in range(count) for k in ("y", "bt")
            ]:
                assert Point.parse(x.descriptor()) == x
                assert Point.from_y(x.y()) == x
                t = x.bt()
                assert Point.from_bt(t) == x
                assert all(t[i : i + 5] == x.block(i // 5) for i in range(0, len(t), 5))
                n += 1
    print("forms", n)
    return n


if __name__ == "__main__":
    import sys

    audit(*map(int, sys.argv[1:]))
