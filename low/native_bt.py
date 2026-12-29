"""BTBMS 的父列语法与原生展开。程序内部所有父号均从 0 起。

森林和列都用 tuple。条目是 (父号, 附高森林)。一个空根是 ((),)，
空森林是 ()。展示和输入时使用网页的、从 1 起的 index 记法。
"""

from __future__ import annotations

import re


def parse_bt(text: str) -> tuple:
    """读一基父号的 BT 森林。语法检查和标准性检查分开进行。"""
    text = re.sub(
        r"\s", "", text.replace("，", ",").replace("（", "(").replace("）", ")")
    )
    if text in ("", "∅", "[]"):
        return ()
    n = len(text)
    pos = 0

    def take(expected):
        nonlocal pos
        if pos >= n or text[pos] != expected:
            raise ValueError(f"第 {pos + 1} 个字符处应为 {expected}")
        pos += 1

    def forest():
        nonlocal pos
        result = []
        while pos < n and text[pos] == "(":
            pos += 1
            if text.startswith("0)", pos):
                result.append(())
                pos += 2
                continue
            column = []
            while True:
                match = re.match(r"[1-9][0-9]*", text[pos:])
                if not match:
                    raise ValueError(f"第 {pos + 1} 个字符处应为正父号")
                parent = int(match.group()) - 1
                pos += len(match.group())
                height = ()
                if pos < n and text[pos] == "^":
                    pos += 1
                    height = forest()
                    if not height:
                        raise ValueError("缺少附高，例 (1^(2))")
                column.append((parent, height))
                if pos >= n or text[pos] != ",":
                    break
                pos += 1
            take(")")
            result.append(tuple(column))
        return tuple(result)

    result = forest()
    if pos != n:
        raise ValueError(f"不能解析第 {pos + 1} 个字符及其后缀")
    return result


def show_bt(forest: tuple) -> str:
    def entry(p, h):
        return str(p + 1) + ("^" + show_bt(h) if h else "")

    def column(c):
        return "(" + (",".join(entry(p, h) for p, h in c) if c else "0") + ")"

    return "".join(column(c) for c in forest) or "∅"


def _key(h, a):
    # 整个附高共享同一个阈值 a，内层不改阈值。
    return tuple(
        tuple(((0, p) if p < a else (1, p - a), _key(k, a)) for p, k in c) for c in h
    )


def _copy(f, root, delta, hole=-1, splice=()):
    """从 root 开始移位；若 hole 非负，替换末路上指定深度的末列。"""
    if hole < 0 and not delta:
        return f
    moved = []
    for i, c in enumerate(f):
        tail = i == len(f) - 1 and hole >= 0
        if tail and hole == 0:
            moved.extend(splice)
        else:
            moved.append(
                tuple(
                    (
                        p + (delta if p >= root else 0),
                        _copy(
                            h,
                            root,
                            delta,
                            hole - 1 if tail and j == len(c) - 1 else -1,
                            splice,
                        ),
                    )
                    for j, (p, h) in enumerate(c)
                )
            )
    return tuple(moved)


def bt_step(forest: tuple, n: int) -> tuple:
    """完整块参数 n。空式固定不动。仅对已经验证的标准输入使用。"""
    if type(n) is not int or n < 0:
        raise ValueError("参数须为非负整数")
    if not forest or not forest[-1]:
        return forest[:-1]

    # 可见栈的第 j 帧记下该森林的起列号和语法本身。
    path = [(0, forest)]
    while path[-1][1][-1][-1][1]:
        start, f = path[-1]
        path.append((start + len(f), f[-1][-1][1]))
    start, f = path[-1]
    depth = len(path) - 1
    query, root = f[-1][:-1], f[-1][-1][0]

    if depth and not query and root == start - 1:
        owner = path[-2][1][-1]
        slot = (owner[-1][0], f[:-1])
        column = owner[:-1] + (slot,) * (n + (len(owner) == 1))
        return _copy(forest, 0, 0, depth - 1, (column,))

    if not n:
        return _copy(forest, 0, 0, depth, ())

    stop = start + len(f) - 1
    if not 0 <= root < stop:
        raise ValueError("末父号未指向可见的严格早列")
    level = max(i for i, (s, _) in enumerate(path) if s <= root)
    origin, body = path[level]
    pos = root - origin
    column = body[pos]
    source = [_key(h, root) for _, h in column]
    target = [_key(h, stop) for _, h in query]
    i = j = 0
    while i < len(source) and j < len(target):
        a, b = source[i], target[j]
        i += int(a <= b)
        j += int(a >= b)
    restore = column[i:]
    suffix = body[pos + 1 :]
    width = stop - root
    z = ()
    for k in range(n, 0, -1):
        head = _copy((query,), root, (k - 1) * width)[0]
        d = k * width
        if suffix:
            extra = tuple((p, _copy(h, root, d)) for p, h in restore)
            z = (head + extra,) + _copy(suffix, root, d, depth - level, z)
        else:
            if not restore:
                raise ValueError("普通步无法恢复活动槽")
            extra = tuple((p, _copy(h, root, d)) for p, h in restore[:-1])
            p, h = restore[-1]
            z = (head + extra + ((p, _copy(h, root, d, depth - level - 1, z)),),)
    return _copy(forest, 0, 0, depth, z)


def _word(f, depth=0):
    for c in f:
        if not c:
            yield 2 * depth, 0, 0
        for j, (p, h) in enumerate(c):
            yield 2 * depth + int(j > 0), int(j == 0), p
            yield from _word(h, depth + 1)


def _prefix(f, count):
    def take(section):
        nonlocal count
        result = []
        for c in section:
            if not count:
                break
            entries = []
            if not c:
                count -= 1
            for p, h in c:
                if not count:
                    break
                count -= 1
                entries.append((p, take(h)))
            result.append(tuple(entries))
        return tuple(result)

    return take(f)


def reachable(top, target):
    """从已知端点作安全截词和真正下降。用 BT 共尾定理的词长界。"""
    word = tuple(_word(target))
    bound = len(word) + 1
    while top > target:
        common = 0
        for w, v in zip(_word(top), word):
            if w != v:
                break
            common += 1
        if common == len(word):
            return True
        cap = _prefix(top, common + 1)
        hi = 0
        while bt_step(cap, hi) < target:
            if hi == bound:
                return False
            hi = min(bound, max(1, hi * 2))
        lo = -1
        while hi - lo > 1:
            mid = (hi + lo) // 2
            if bt_step(cap, mid) < target:
                lo = mid
            else:
                hi = mid
        top = bt_step(cap, hi)
    return top == target
