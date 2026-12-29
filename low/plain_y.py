"""无提取、弱岩浆 ω-Y，在本文闭区间内使用的父表。

每列的记录为 (普通行父号元组, 是否另有一个顶标记)。所有号从 0 起。
允许空词。数值读入只需实际行质量和本列的两个自由位置。
"""

from __future__ import annotations

import re
from bisect import bisect_left
from decimal import Decimal
from itertools import accumulate


def _integer(text):
    """已通过十进制语法检查。大整数也不改进程的默认读写配置。"""
    return int(text) if len(text) < 640 else int(Decimal(text))


def _show_integer(n):
    return str(n) if n.bit_length() < 2000 else str(Decimal(n))


def parse_y(text):
    s = text.strip().replace("，", ",")
    if s in ("", "∅", "[]", "()"):
        return ()
    if (s[0], s[-1]) in (("[", "]"), ("(", ")")):
        s = s[1:-1].strip()
    if not re.fullmatch(r"[0-9]+(?:(?:\s*,\s*|\s+)[0-9]+)*", s):
        raise ValueError("数列只允许逗号或空格分隔的正整数")
    result = tuple(map(_integer, re.split(r"\s*,\s*|\s+", s)))
    if result and (result[0] != 1 or any(i <= 0 for i in result)):
        raise ValueError("非空 ω-Y 应以 1 开始，所有项均为正整数")
    return result


def show_y(y):
    return ",".join(map(_show_integer, y)) or "∅"


def row_roots(g):
    roots = []
    for p, _ in g:
        # 在第 r 行的父若刚好只具备 r 条更低的行，它就是行名的根。
        roots.append(
            tuple(a if len(roots[a]) == r else roots[a][r] for r, a in enumerate(p))
        )
    return tuple(roots)


def _values(parents, tag, old):
    a = [1 + int(tag)] * (len(parents) + 1)
    for r in reversed(range(len(parents))):
        a[r] = a[r + 1] + old[parents[r]][r]
    return a


def decode(g):
    values = []
    for p, m in g:
        values.append(_values(p, m, values))
    return tuple(v[0] for v in values)


def encode(y):
    g, masses, old = [], [], []
    for j, value in enumerate(y):
        residue = value
        p = []
        tag = False
        for a in range(j - 1, -1, -1):
            if residue <= y[a]:
                continue
            r = bisect_left(masses[a], residue - y[a])
            if r == len(masses[a]):
                raise ValueError("超出本段支持的行型")
            residue -= masses[a][r]
            if not g[a][1] and r == len(g[a][0]) + 1:
                if tag:
                    raise ValueError("本段内每列至多一个顶标记")
                tag = True
                r -= 1
            if r >= len(p):
                p.extend([a] * (r + 1 - len(p)))
        if residue != 1:
            raise ValueError("列值不能分解")
        w = _values(p, tag, old)
        if w[0] != value:
            raise ValueError("列值回读不一致")
        g.append((tuple(p), tag))
        old.append(w)
        if tag:
            if not p or p[1:] != [p[-1]] * (len(p) - 1):
                raise ValueError("不能识别副列")
            # 本段内带标记列只会在第一行被后项使用。
            masses.append((w[1],))
        else:
            masses.append(tuple(accumulate(w[1:] + [1, 1])))
    return tuple(g)


def step_profile(g, n):
    if type(n) is not int or n < 0:
        raise ValueError("参数须为非负整数")
    if not g or n == 0 or not g[-1][0]:
        return g[:-1]
    out = list(g[:-1])
    p, tagged = g[-1]
    a = p[-1]
    d = len(p) - 1
    x = len(g) - 1
    w = x - a

    def shift(s, i):
        return tuple(q + i * w if q >= a else q for q in s)

    if not tagged:
        for i in range(1, n + 1):
            out.append((shift(p[:d], i - 1) + g[a][0][d:], g[a][1]))
            out.extend((shift(v, i), b) for v, b in g[a + 1 : x])
    else:
        names = row_roots(g)

        def duplicate(j, i):
            s = g[j][0]
            if a in names[j]:
                k = names[j].index(a)
                s = s[:k] + (s[k],) * i + s[k:]
            return shift(s, i)

        for i in range(1, n + 1):
            out.append((duplicate(x, i - 1), False))
            out.extend((duplicate(j, i), g[j][1]) for j in range(a + 1, x))
    return tuple(out)


def y_step(y, n):
    return decode(step_profile(encode(y), n))


def reachable(top, y):
    """只用于本段内的标准性检查。每轮固定至少一个数字。"""
    if y and (y[0] != 1 or any(type(n) is not int or n < 1 for n in y)):
        return False
    while top > y:
        i = 0
        while i < len(y) and top[i] == y[i]:
            i += 1
        if i == len(y):
            return True
        # 上界截到第一处不等，再用可达的末列减一，直接到 y[i]+1。
        g = encode(y[:i] + (y[i] + 1,))
        width = i - g[-1][0][-1]
        copies = (len(y) - i + width - 1) // width
        top = decode(step_profile(g, copies)[: len(y)])
    return top == y
