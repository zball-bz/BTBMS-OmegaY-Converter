"""连续原生支的命令行读写与按位访问。"""

from __future__ import annotations

import re

from low.plain_y import _integer, parse_y, show_y
from low.plain_y import _show_integer as num

from . import grade_gap as gp
from . import grade_pair as pair
from .branch_chain import Chain
from .branch_tail import BARE, EmptyTail, Orbit, Ordinary, Tail


def natural(s):
    if not s.isascii() or not s.isdecimal():
        raise ValueError("支号和次数须为非负十进制数")
    return _integer(s)


def signature(z):
    if isinstance(z, EmptyTail):
        return "P[;0]"
    if isinstance(z, Orbit):
        return signature(z.context) + "/" + z.side + num(z.n)
    if isinstance(z, Ordinary):
        return "J" + signature(z.context)[1:] + gp.format_bt(z.value)
    k = "P" if isinstance(z, Chain) else "K"
    end = z.last if k == "P" else z.v
    return (
        k
        + "["
        + ",".join(num(a) + "^" + num(b) for a, b in zip(z.levels, z.counts))
        + ";"
        + num(end)
        + "]"
    )


def _path(t):
    if t.startswith("M[") and t.endswith("]"):
        t = t[2:-1].replace("][", "/")
    q = t.split("/")
    d = natural(q[0])
    left = d + 1
    levels = []
    counts = []
    for piece in q[1:]:
        u, sep, r = piece.partition("*")
        n = natural(u)
        width = natural(r) if sep else 1
        if not 1 <= width <= left:
            raise ValueError("从 M[d] 再取至多 d+1 个 BT 支号")
        if n:
            levels.extend(range(left, left - width, -1))
            counts.extend([n] * width)
        left -= width
    if left:
        return Chain(tuple(levels) + (left,), tuple(counts))
    return Tail.at_end(tuple(levels), tuple(counts))


def _signature(s):
    if s == "P[;0]":
        return EmptyTail()
    m = re.fullmatch(r"([PKJ])\[([0-9^,]*);([0-9]+)\](.*)", s)
    if not m:
        return _path(s)
    mode, ns, level, value = m.groups()
    data = []
    if ns:
        for item in ns.split(","):
            t, sep, n = item.partition("^")
            data.append((natural(t), natural(n) if sep else 1))
    a = tuple(t for t, n in data)
    b = tuple(n for t, n in data)
    v = natural(level)
    if mode == "J":
        if not value:
            raise ValueError("J 的括号以后需要一份非空普通 BT 森林")
        h = Tail(a, b, v)
        u = gp.parse_bt(value)
        if not u or u >= h.code():
            raise ValueError("普通尾不在要求范围内")
        return Ordinary(h, u, pair.invert(u))
    if value:
        raise ValueError("参数式末尾有多余内容")
    if mode == "P":
        return Chain(a + (v,), b)
    return Tail(a, b, v)


def parse(s):
    s = "".join(s.replace("，", ",").split())
    q, sep, end = s.rpartition("/")
    if sep and end[:1] in ("B", "Y"):
        t = _signature(q)
        if not isinstance(t, Tail):
            raise ValueError("末尾的 B 或 Y 真支要求正好降到带旧号的裸端 K")
        return t.branch(end[0], natural(end[1:]))
    return _signature(s)


def from_bt(b):
    if b == BARE:
        return EmptyTail()
    try:
        return Chain.from_bt(b)
    except ValueError:
        return Ordinary.from_bt(b)


def from_y(y):
    if tuple(y) == (1, 2):
        return EmptyTail()
    try:
        return Chain.from_y(y)
    except ValueError:
        return Ordinary.from_y(y)


def digits(z, s):
    if not s:
        return []
    out = []
    for v in s.replace("，", ",").split(","):
        v = v.strip()
        i = -natural(v[1:]) if v.startswith("-") else natural(v)
        if i < 0:
            i += z.size
        if not 0 <= i < z.size:
            raise ValueError("下标越过 Y 词")
        out.append({"i": i, "value": num(z.digit(i))})
    return out


def report(mode, text, *, compact=False, at=None):
    if mode == "chain":
        z = parse(text)
    elif mode == "chain-bt":
        z = from_bt(gp.parse_bt(text))
    elif mode == "chain-y":
        z = from_y(parse_y(text))
    else:
        raise ValueError("选择 chain、chain-bt 或 chain-y")
    label = signature(z)
    if parse(label) != z:
        raise ArithmeticError("参数式未能读回")
    pts = digits(z, at)
    out = dict(
        mode=mode,
        description=label,
        size=z.size,
        atoms=z.atoms,
        positions=pts,
        exact=False,
        proof_status="draft",
        proof="experimental/branch_chain.md"
        if isinstance(z, Chain)
        else "experimental/branch_tail.md",
        compact=compact,
        parameter_check=True,
        roundtrip=False,
    )
    summary = label + "    Y 词长 " + num(z.size) + "    BT 紧凑原子数 " + num(z.atoms)
    if compact:
        out["status"] = "用连续取支公式核对参数，未展开整项，证明稿待复核"
        note = "P 为正纯端，P[;0] 为空高，K 为裸端，J 带普通森林。分号前 t^n 表示在级 t 嵌套 n 次。"
        out["notation"] = note
    else:
        t = z.code()
        y = z.y()
        if len(y) != z.size or from_y(y).code() != t or from_bt(t).y() != y:
            raise ArithmeticError("连续取支式未能反向还原")
        if any(num(y[v["i"]]) != v["value"] for v in pts):
            raise ArithmeticError("按位读数与整词不符")
        out.update(
            y=show_y(y),
            bt=gp.format_bt(t),
            roundtrip=True,
            status="按连续取支公式换算并从两个方向复原，证明稿待复核",
        )
        summary += "\n" + out["y"] + "  ↔  " + out["bt"]
    for row in pts:
        summary += "\nY[" + num(row["i"]) + "] = " + row["value"]
    if pts:
        summary += "\n位置从 0 开始，负下标由末尾回数。"
    out["result"] = summary
    return out
