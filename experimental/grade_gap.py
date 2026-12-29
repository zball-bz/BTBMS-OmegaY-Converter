"""弱 ω-Y 与 BTBMS 的次数压缩。两侧都允许任意附高和真实旧号。

BT 使用 full.grades 的次数表。紧凑写法 (z,z){r} 表示同一高度开头的 r 个双宿主。
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate, pairwise

from full import grades as gr
from full import weak_y as w
from low.plain_y import _integer, _show_integer, parse_y, show_y

from . import graded_letters as whole


def y_levels(table):
    """出现过的地址对的次数，含 0、1 两个保留级。"""
    return {0, 1} | {k for row in table for a in row for _, _, k in a}


def active(code):
    for c in code:
        for _, (d, v) in c:
            yield d + bool(v)
            yield from active(v)


def b_levels(code):
    return {0, 1} | set(active(code))


def move_y(table, fn):
    return tuple(
        tuple(tuple((a, p, fn(k)) for a, p, k in h) for h in row) for row in table
    )


def move_bt(code, fn):
    """纯费的级别为 d，带非双尾的为 d+1。父号已去除所有双宿主前段。"""
    return tuple(
        tuple((p, (fn(d + bool(t)) - bool(t), move_bt(t, fn))) for p, (d, t) in c)
        for c in code
    )


@dataclass(frozen=True, slots=True)
class Cut:
    first: int
    after: int
    size: int


def pack(levels, keep):
    levels = sorted(levels)
    cuts = []
    d = {0: 0}
    for x, y in pairwise(levels):
        m = keep(y)
        if m < 2:
            raise ValueError("至少为 2 才能保留一个空档")
        d[y] = d[x] + min(y - x, m)
        if y - x > m:
            cuts.append(Cut(d[x] + 1, d[y], y - x - m))
    return d, tuple(cuts)


def expand(gaps):
    at = [k for k, _ in gaps]
    amount = tuple(accumulate((n for _, n in gaps), initial=0))
    return lambda d: d + amount[bisect_right(at, d)]


def shift_table(table, amounts):
    # 右到左插入，合成时每个门槛都仍是原来的坐标。
    return move_y(table, expand(amounts))


def _decode(table):
    y = w.decode(table, check=True)
    if w.encode(y) != table:
        raise ArithmeticError("地址表的整数校验没有通过")
    return y


def _to_bt(y, info=None):
    source = w.encode(y)
    values = y_levels(source)
    label, cuts = pack(values, lambda _: 2)
    if not cuts:
        rep = y
    else:
        rep = _decode(move_y(source, label.__getitem__))
    b = gr.encode(whole.predict(rep), check=False)
    # 每个空档在短表上只留一格。位于此格的纯前驱必须随上端一同提高。
    gaps = tuple((c.after - 1, c.size) for c in cuts)
    if info is not None:
        info.update(
            representative_y=show_y(rep),
            representative_bt=format_bt(b),
            gaps=gaps,
            observed=tuple(sorted(values)),
        )
    return move_bt(b, expand(gaps)) if gaps else b


def _to_y(code, info=None, *, width=4):
    levels = b_levels(code)
    attempts = 0
    while True:
        attempts += 1
        label, cuts = pack(levels, lambda _: width)
        compressed = move_bt(code, label.__getitem__) if cuts else code
        b = gr.decode(compressed, check=True)
        y = whole.invert(b)
        if not cuts:
            gaps = ()
            answer = y
            break
        source = w.encode(y)
        occupied = y_levels(source)
        gaps = []
        missed = False
        for c in cuts:
            # 差 4 的中间位置距离两端各为 2，按次数支撑公式必须留空。
            if width == 4:
                pos = c.first + 1
                if pos in occupied:
                    raise ArithmeticError(("四格界与实际地址冲突", c, compressed, y))
            else:
                pos = next(
                    (k for k in range(c.first, c.after) if k not in occupied), None
                )
            if pos is None:
                # 同时加宽各间隔，以获得只依赖最终 Y 词实际次数集合的统一上界。
                missed = True
                break
            else:
                gaps.append((pos, c.size))
        if missed:
            width *= 2
            continue
        answer = _decode(shift_table(source, gaps))
        break
    if info is not None:
        info.update(
            representative_y=show_y(y),
            representative_bt=format_bt(compressed),
            gaps=tuple(gaps),
            observed=tuple(sorted(levels)),
            attempts=attempts,
            spacing=width,
        )
    return answer


def predict(y, *, check=True, info=None):
    """从原生标准 Y 写出紧凑的 BT 次数表，默认以独立的逆压缩核对。"""
    t = tuple(y)
    b = _to_bt(t, info)
    if check and _to_y(b) != t:
        raise ArithmeticError("次数压缩未能反读原 Y 词")
    return b


def invert(code, *, check=True, info=None):
    """从标记化的 BT 次数表恢复标准 Y。"""
    y = _to_y(code, info)
    if check and _to_bt(y) != code:
        raise ArithmeticError("次数压缩未能反读原 BT 表")
    return y


def format_bt(code):
    """一基实号。只打印双宿主的重复数，不产生中间的所有占位号。"""

    def section(series, stack, start):
        out = []
        for x, c in enumerate(series, start):
            fields = []
            for p, (d, tail) in c:
                if type(d) is not int or d < 0 or not 0 <= p < len(stack):
                    raise ValueError("次数或父号越界")
                value = _show_integer(stack[p])
                if d or tail:
                    value += "^"
                    if d:
                        host = _show_integer(x)
                        value += "(" + host + "," + host + ")"
                        if d > 1:
                            value += "{" + _show_integer(d) + "}"
                    if tail:
                        value += section(tail, stack + [x], x + d + 1)
                fields.append(value)
            out.append("(" + (",".join(fields) or "0") + ")")
            stack.append(x)
        return "".join(out)

    return section(code, [], 1) if code else "∅"


def parse_bt(text):
    """接受通常的一基写法，或在各层宿主双列后用花括号给出正重复数。"""
    text = re.sub(
        r"\s", "", text.replace("，", ",").replace("（", "(").replace("）", ")")
    )
    if text in ("∅", "[]", ""):
        return ()
    cursor = 0
    length = len(text)

    def take(mark):
        nonlocal cursor
        if cursor >= length or text[cursor] != mark:
            raise ValueError(f"第 {cursor + 1} 个字符处应为 {mark}")
        cursor += 1

    count = re.compile(r"\(([1-9][0-9]*),([1-9][0-9]*)\)(?:\{([1-9][0-9]*)\})?")
    number = re.compile(r"[1-9][0-9]*")

    def sequence(lookup, start):
        nonlocal cursor
        items = []
        while cursor < length and text[cursor] == "(":
            take("(")
            x = start + len(items)
            col = []
            if text[cursor : cursor + 2] == "0)":
                cursor += 1
            else:
                while True:
                    match = number.match(text, cursor)
                    if not match:
                        raise ValueError(f"第 {cursor + 1} 个字符处缺少正父号")
                    p = lookup.get(_integer(match.group()))
                    if p is None:
                        raise ValueError("父号越界或指向已收起的双宿主")
                    cursor = match.end()
                    d = 0
                    body = ()
                    if text[cursor : cursor + 1] == "^":
                        cursor += 1
                        while rep := count.match(text, cursor):
                            if _integer(rep[1]) != x or _integer(rep[2]) != x:
                                break
                            d += _integer(rep[3]) if rep[3] else 1
                            cursor = rep.end()
                        if text[cursor : cursor + 1] == "(":
                            body = sequence({**lookup, x: len(lookup)}, x + d + 1)
                        if not d and not body:
                            raise ValueError("缺少高度")
                    col.append((p, (d, body)))
                    if text[cursor : cursor + 1] != ",":
                        break
                    cursor += 1
            take(")")
            lookup[x] = len(lookup)
            items.append(tuple(col))
        return tuple(items)

    result = sequence({}, 1)
    if cursor != length:
        raise ValueError(f"第 {cursor + 1} 个字符处有多余内容")
    return result


def report(mode, text):
    info = {}
    if mode == "compact-y":
        y = parse_y(text)
        t = predict(y, info=info)
    elif mode == "compact-bt":
        t = parse_bt(text)
        y = invert(t, info=info)
    else:
        raise ValueError("选择 compact-y 或 compact-bt")
    yy, bb = show_y(y), format_bt(t)
    return dict(
        y=yy,
        bt=bb,
        mode=mode,
        exact=False,
        proof="experimental/grade_gap.md",
        proof_status="draft",
        roundtrip=True,
        compression=info,
        status="按已用次数的间隙换算，核对代表、原词和次数表往返，证明稿待复核",
        notation="(z,z){d} 表示同一高度内实际连续的 d 枚双宿主。包含它们计算实际父号。",
        result=yy + "  ↔  " + bb,
    )
