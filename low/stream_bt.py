"""BTBMS 原生标准性。按紧凑字面逐个下降，每次只读所需的共尾段。

简证见 stream_bt.md。保留 native_bt.reachable 作为独立的实际展开算法。
"""

from __future__ import annotations

from dataclasses import dataclass

from .native_bt import _word


@dataclass(slots=True)
class Column:
    depth: int
    start: int
    slots: list[int]


def _end(slots, i, stop):
    return slots[i + 1] if i + 1 < len(slots) else stop


class Prefix:
    """已读入的紧凑字、可见位置表、各层当前最末列。"""

    def __init__(self):
        self.word = []
        self.stack = []
        self.last = []

    def take(self, tok):
        m, first, _ = tok
        depth = m // 2
        if len(self.last) > depth + 1:
            del self.last[depth + 1 :]
            del self.stack[self.last[depth] + 1 :]
        j = len(self.word)
        if m % 2:
            self.stack[-1].slots.append(j)
        else:
            if len(self.last) == depth:
                self.last.append(len(self.stack))
            else:
                self.last[-1] = len(self.stack)
            self.stack.append(Column(depth, j, [j] if first else []))
        self.word.append(tok)

    def cmp(self, ix, end_x, x, iz, end_z, z):
        """比较已出现的两个高度的 _key ，不另建移位后的森林。"""
        w = self.word
        dx = w[ix][0] // 2 * 2
        dz = w[iz][0] // 2 * 2
        i = ix + 1
        j = iz + 1
        while i < end_x and j < end_z:
            m, f, p = w[i]
            n, g, q = w[j]
            if m - dx != n - dz:
                return m - dx - (n - dz)
            if f != g:
                return f - g
            if f or m % 2:
                if (p < x) != (q < z):
                    return 1 if p >= x else -1
                d = p - q if p < x else (p - x) - (q - z)
                if d:
                    return d
            i += 1
            j += 1
        return (end_x - i) - (end_z - j)

    def lower(self, tok):
        """输入是当前标准紧凑前缀紧接的一个标准原子。给出其基本列极限的余字。"""
        m, first, x = tok
        if not first and not m % 2:
            return
        d = m // 2
        w = self.word
        stop = len(w)
        col = self.last[d] if d < len(self.last) else len(self.stack) - 1
        z = col + first
        left = self.stack[x]
        if d and first:
            # 进入一枚宿主的内价，以单宿主终止。较小支只重复所有者的末槽。
            owner = self.last[d - 1]
            if owner == x:
                j = left.slots[-1]
                while True:
                    yield (2 * d - 1, 0, w[j][2])
                    for k in range(j + 1, stop):
                        yield w[k]
        r = left.slots
        q = [] if first else self.stack[z].slots
        end = stop
        if x + 1 <= col and self.stack[x + 1].depth == left.depth:
            end = self.stack[x + 1].start
        i = j = 0
        while i < len(r) and j < len(q):
            diff = self.cmp(r[i], _end(r, i, end), x, q[j], _end(q, j, stop), z)
            i += diff <= 0
            j += diff >= 0
        if i < len(r):
            start = r[i]
        elif not q and not r:
            # 恢复后首列为空。空列本身占一个紧凑原子。
            start = left.start
        else:
            start = end
        if start >= stop:
            raise ArithmeticError(("空周期", tok, x, z))
        shift = 2 * (d - left.depth)
        width = z - x
        block = 1
        while True:
            dz = shift * block
            dp = width * block
            for k in range(start, stop):
                a, b, p = w[k]
                if p >= x and (a % 2 or b):
                    p += dp
                if k == start and q and i < len(r):
                    a, b = 2 * left.depth + 1, 0
                yield a + dz, b, p
            block += 1


def _match(top, target):
    t = Prefix()
    bound = iter(_word(top))
    for tok in _word(target):
        a = next(bound, None)
        while a is not None and tok < a:
            bound = t.lower(a)
            a = next(bound, None)
        if a != tok:
            return None
        t.take(tok)
    return t, bound


def reachable_stream(top, target):
    """top 须为标准端点。判定 target 是否标准且不大于 top。"""
    return _match(top, target) is not None


def continuations(top, target):
    """依原生序从大到小给出接在标准前缀上的全部下一原子，允许取到 top。"""
    state = _match(top, target)
    if state is None:
        raise ValueError("给定的表不是这一端点之内的标准前缀")
    t, bound = state
    a = next(bound, None)
    while a is not None:
        yield a
        bound = t.lower(a)
        a = next(bound, None)


def extend_atom(f, tok):
    """在紧凑词末追加一枚允许的原子。"""
    m, first, p = tok
    if m >= 2:
        c = f[-1]
        q, h = c[-1]
        out = extend_atom(h, (m - 2, first, p))
        return f[:-1] + (c[:-1] + ((q, out),),)
    if m:
        return f[:-1] + (f[-1] + ((p, ()),),)
    return f + ((((p, ()),) if first else ()),)


def children(top, prefix):
    """全体延长一个紧凑原子所得的标准表，由大到小，至多等于 top。"""
    for a in continuations(top, prefix):
        yield extend_atom(prefix, a)
