"""正纯链到裸端和闭普通端。参见 branch_tail.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

from full import grades as gr
from full import weak_y as w

from . import closed_column as cc
from . import grade_pair as pair
from .branch_chain import Chain, initial, panel, positive

UNIT = ((),)
TWO = ((), ())
BARE = ((), ((0, (0, ())),))


def wrap(levels, counts, h):
    z = 1 + sum(counts)
    for t, n in reversed(tuple(zip(levels, counts))):
        for _ in range(n):
            z -= 1
            h = (t - 1, (((z, (0, ())), (0, h)),))
    return ((), ((0, h),))


def _body(z, forest):
    return tuple(
        ((z, (0, ())),) if not c else gr._move((c,), lambda p: p + z + 1)[0]
        for c in forest
    )


def _forest(z, body):
    return tuple(
        () if c == ((z, (0, ())),) else gr._move((c,), lambda p: p - z - 1)[0]
        for c in body
    )


@dataclass(frozen=True)
class Tail:
    """头部 φ 的实级、重复数和闭端的级 v。"""

    levels: tuple[int, ...]
    counts: tuple[int, ...]
    v: int

    def __post_init__(self):
        if (
            not all(map(positive, self.levels + self.counts + (self.v,)))
            or len(self.levels) != len(self.counts)
            or any(t <= u for t, u in pairwise(self.levels))
            or self.levels
            and self.v > self.levels[-1]
        ):
            raise ValueError("前缀各级须严格递减且不低于末级，重复数须为正")

    @classmethod
    def path(cls, d, *branches):
        if (
            type(d) is not int
            or d < 0
            or len(branches) != d + 1
            or not any(branches)
            or any(type(t) is not int or t < 0 for t in branches)
        ):
            raise ValueError("这里须从 M[d] 再取 d+1 次支，至少有一个非零支号")
        used = [(d + 1 - i, t) for i, t in enumerate(branches) if t]
        v, n = used[-1]
        if n == 1:
            used.pop()
        else:
            used[-1] = (v, n - 1)
        return cls(tuple(v for v, _ in used), tuple(n for _, n in used), v)

    @property
    def atoms(self):
        return 2 + 2 * (sum(x * y for x, y in zip(self.levels, self.counts)) + self.v)

    @cached_property
    def shape(self):
        return Chain(self.levels, self.counts[:-1]) if self.levels else None

    @property
    def length(self):
        return self.shape.size + 3 * (self.counts[-1] - 1) if self.levels else 4

    @property
    def size(self):
        """裸端（星号）对应的原词长度。"""
        return self.length + 3

    def prefix_digit(self, i):
        if not 0 <= i < self.length:
            raise IndexError(i)
        if not self.levels:
            return (1, self.v + 2, self.v + 3, 2)[i]
        shape = self.shape
        if i < shape.size - 4:
            return shape.digit(i)
        k = shape.leaves - 1
        stack, groups = shape.span(k)
        a, triples, closing = panel(stack, self.levels[0], groups)
        shift = sum((t[2] - a) * n for t, n in zip(triples[:-1], self.counts[:-1]))
        x, y, z = triples[-1]
        j = i - (shape.size - 4)
        if i == self.length - 1:
            return shift + (z - a) * self.counts[-1] + closing
        return shift + (z - a) * (j // 3) + (x, y, z)[j % 3]

    def digit(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        return (
            self.prefix_digit(i)
            if i < self.length
            else self.v + (4, 7, 9)[i - self.length]
        )

    def prefix(self):
        if self.shape is None:
            return (1, self.v + 2, self.v + 3, 2)

        def create():
            yield from initial(self.levels[0])
            k = self.shape.leaves - 1
            for b in range(k):
                yield from self.shape.block(b)
            stack, l = self.shape.span(k)
            a, triples, closing = panel(stack, self.levels[0], l)
            yield a
            shift = 0
            for n, (x, y, z) in zip(self.counts, triples):
                for _ in range(n):
                    yield x + shift
                    yield y + shift
                    yield z + shift
                    shift += z - a
            yield closing + shift

        return tuple(create())

    def code(self, value=None, *, check=True):
        """value=None 为 K，非空的次数表为 J(value)。空表专用于 K 的第零支。"""
        z = 1 + sum(self.counts)
        tail = (((z, (0, ())), (0, (0, ()))),) if value is None else _body(z, value)
        b = wrap(self.levels, self.counts, (self.v - 1, tail))
        if check and value:
            if value >= self.code():
                raise ValueError("普通尾没有严格小于裸端")
            pair.invert(value)
        return b

    def y(self, value=None, *, check=True):
        """value 为普通森林对应的非空 Y 词。省略则取 K 的 Y 词。"""
        if value is None:
            return self.prefix() + (self.v + 4, self.v + 7, self.v + 9)
        value = tuple(value)
        if not value:
            raise ValueError("普通尾不可为空")
        if check and (not w.standard(value) or value >= self.y()):
            raise ValueError("普通尾没有通过原生检查或严格支撑")
        if not self.levels and value == (1,):
            return (1, self.v + 2)
        return (
            self.prefix()
            + (self.v + 4,)
            + tuple(self.v + 6 + x for x in cc._private(value))
        )

    @classmethod
    def from_bt(cls, code, *, check=True):
        if len(code) != 2 or code[0] or len(code[1]) != 1 or code[1][0][0]:
            raise ValueError("须给出首根后的一笔嵌套")
        d, t = code[1][0][1]
        levels = []
        counts = []
        z = 1
        while (
            len(t) == 1
            and len(t[0]) == 2
            and t[0][0] == (z, (0, ()))
            and t[0][1][0] == 0
        ):
            if t[0][1][1] == (0, ()):
                break
            if levels and levels[-1] == d + 1:
                counts[-1] += 1
            else:
                levels.append(d + 1)
                counts.append(1)
            d, t = t[0][1][1]
            z += 1
        u = cls(tuple(levels), tuple(counts), d + 1)
        if t == (((z, (0, ())), (0, (0, ()))),):
            value = None
        elif t and t[0] == ((z, (0, ())),):
            value = _forest(z, t)
        else:
            raise ValueError("最内层没有裸端或独立普通端")
        if u.code(value, check=check) != code:
            raise ValueError("BT 表未能按层复原")
        return u, value

    @classmethod
    def from_y(cls, y):
        y = tuple(y)
        if not y or y[0] != 1 or not all(map(positive, y)):
            raise ValueError("需要标准 Y 词")
        if len(y) == 2 and y[1] >= 3:
            return cls((), (), y[1] - 2), (1,)
        if len(y) < 5:
            raise ValueError("Y 词过短")
        try:
            p = y.index(2)
        except ValueError:
            raise ValueError("Y 词缺少 2") from None
        if p not in (3, 4) or p + 1 >= len(y):
            raise ValueError("起始冠的长度不符")
        end = len(y) - 1 - y[::-1].index(min(y[p + 1 :]))
        v = y[end] - 4
        if p == 3:
            ctx = cls((), (), v)
        else:
            cuts = [i for i in range(1, end) if y[i] < y[i - 1]]
            n = len(cuts)
            if not cuts or cuts[0] != 4 or n & (n - 1):
                raise ValueError("起首下降数不符合要求")
            cuts.append(end)
            levels = [y[1] - 2]
            counts = []
            total = 0
            for i in range(n.bit_length()):
                k = 1 << i
                if k < n:
                    levels.append(y[cuts[k]] - 4)
                length = cuts[k] - cuts[k - 1] - 2
                if length % 3:
                    raise ValueError("三元组数不符")
                counts.append(length // 3 - total)
                total = length // 3
            ctx = cls(tuple(levels), tuple(counts), v)
        if ctx.length != end or ctx.prefix() != y[:end]:
            raise ValueError("嵌套长度或头部不吻合")
        raw = tuple(i - v - 6 for i in y[end + 1 :])
        if raw == (1, 3):
            u = None
        else:
            if any(i <= 0 for i in raw):
                raise ValueError("普通尾平移后出现非正数")
            u = cc._recover(raw)
        if ctx.y(u) != y:
            raise ValueError("Y 词未能复原")
        return ctx, u

    def previous(self):
        """K[0]。末 φ 中的空高只会生成另一枚裸端或一枚正纯件。"""
        if self.v > 1:
            return Chain(self.levels + (self.v - 1,), self.counts)
        if not self.levels:
            return EmptyTail()
        v = self.levels[-1]
        if self.counts[-1] == 1:
            return Tail(self.levels[:-1], self.counts[:-1], v)
        return Tail(self.levels, self.counts[:-1] + (self.counts[-1] - 1,), v)

    @classmethod
    def at_end(cls, levels, counts):
        """收尾的裸槽是最后一层 φ 的一部分。"""
        if not levels:
            return EmptyTail()
        if counts[-1] == 1:
            return cls(levels[:-1], counts[:-1], levels[-1])
        return cls(levels, counts[:-1] + (counts[-1] - 1,), levels[-1])

    def branch(self, side, n):
        return Orbit(self, side, n)


@dataclass(frozen=True, slots=True)
class EmptyTail:
    """所有支号为 0，末件已经是裸价。"""

    size = 2
    atoms = 2

    def code(self):
        return BARE

    def y(self):
        return (1, 2)

    def digit(self, i):
        if i not in (0, 1):
            raise IndexError(i)
        return i + 1


def crown_size(c):
    if isinstance(c, EmptyTail):
        return 1
    if isinstance(c, Tail) and not c.levels:
        return 3
    return 4


@dataclass(frozen=True)
class Ordinary:
    context: Tail
    value: tuple
    value_y: tuple

    @classmethod
    def from_bt(cls, b):
        t, v = Tail.from_bt(b, check=False)
        if v is None:
            return t
        if v >= t.code():
            raise ValueError("普通尾必须严格小于裸端")
        return cls(t, v, pair.invert(v))

    @classmethod
    def from_y(cls, y):
        t, v = Tail.from_y(y)
        if v is None:
            return t
        b = pair.predict(v)
        if b >= t.code():
            raise ArithmeticError("普通尾的两端支撑不符")
        return cls(t, b, v)

    def y(self):
        return self.context.y(self.value_y, check=False)

    def code(self):
        return self.context.code(self.value, check=False)

    @cached_property
    def suffix(self):
        a = self.context.v + 4
        return (a,) + tuple(a + 2 + i for i in cc._private(self.value_y))

    @property
    def short(self):
        return not self.context.levels and self.value == UNIT

    @property
    def size(self):
        return 2 if self.short else self.context.length + len(self.suffix)

    @property
    def atoms(self):
        def count(t):
            return sum(
                1 if not c else sum(1 + 2 * d + count(h) for p, (d, h) in c) for c in t
            )

        return self.context.atoms - 2 + count(self.value)

    def digit(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        if self.short:
            return (1, self.context.v + 2)[i]
        if i < self.context.length:
            return self.context.prefix_digit(i)
        return self.suffix[i - self.context.length]


@dataclass(frozen=True)
class Orbit:
    context: Tail
    side: str
    n: int

    def __post_init__(self):
        if self.side not in ("B", "Y") or type(self.n) is not int or self.n < 0:
            raise ValueError("指定 B、Y 和非负支号")

    @cached_property
    def prev(self):
        return self.context.previous()

    @property
    def base(self):
        return crown_size(self.context)

    @property
    def period(self):
        return self.context.size - self.base - 1

    @property
    def count(self):
        return self.n + (self.side == "Y")

    @property
    def size(self):
        if self.side == "Y":
            return self.base + self.period * self.count
        if not self.n:
            return self.prev.size
        return self.base + self.period * self.n + self.prev.size - crown_size(self.prev)

    @property
    def atoms(self):
        seed = 2 if self.side == "Y" else self.prev.atoms
        return seed + self.count * (self.context.atoms - 2)

    def code(self):
        b = TWO if self.side == "Y" else self.prev.code()
        for _ in range(self.count):
            b = self.context.code(b, check=False)
        return b

    def y(self):
        if not self.count:
            return self.prev.y()
        c = self.context
        word = c.y()
        piece = word[self.base : -1]
        step = c.v + 6
        terms = word[: self.base] + tuple(
            v + i * step for i in range(self.count) for v in piece
        )
        if self.side == "Y":
            return terms
        return terms + tuple(
            v + self.n * step for v in self.prev.y()[crown_size(self.prev) :]
        )

    def digit(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        if not self.count:
            return self.prev.digit(i)
        if i < self.base:
            return self.context.digit(i)
        q, d = divmod(i - self.base, self.period)
        if q < self.count:
            return self.context.digit(self.base + d) + q * (self.context.v + 6)
        j = i - self.base - self.count * self.period + crown_size(self.prev)
        return self.prev.digit(j) + self.n * (self.context.v + 6)
