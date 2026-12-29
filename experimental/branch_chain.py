"""M 的连续 BT 真支，直到正纯末项。Y 整词与按位置读取，见 branch_chain.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise

from full import chain_mass as cm


def extend(ns, v):
    """给定尚未处理的高行余量，补入前缀各实根的全部事件。"""
    for s in reversed(ns):
        v = cm.act(cm.weight(len(v) + 1, s), (1,) + v)
    return v


@lru_cache(1024)
def triple(stack, t, j):
    """锚为 a_0,...,a_r，给最末锚付到 H=(a_j,t) 的三点。"""
    r = len(stack)
    if j < r and t != stack[j]:
        raise ArithmeticError((stack, t, j))
    after = cm.direct(stack[j + 1 :]) if j < r else ()
    x, y = extend((0,) + stack[:j] + (t,), after + (1, 1))[-2:]
    z = 2 * y - x - (t - 1) * (2 + sum(after))
    return x, y, z


def signal(stack, j):
    suffix = cm.direct(stack[j:])
    return extend((0,) + stack[:j], suffix + (suffix[-1] + 1,))[-1]


def _matrices(keys):
    """次数递增，所需的左上主子阵越来越小，共用矩阵递推。"""
    n = len(keys) + 2
    if n < 20:
        return [cm.weight(n - i, k) for i, k in enumerate(keys)]
    mat = cm.unit(n)
    prev = -1
    result = []
    for i, s in enumerate(keys):
        order = n - i
        if s - prev > order * (order - 1) // 2:
            mat = cm.weight(order, s)
        else:
            mat = mat[:order]
            for _ in range(s - prev):
                mat = cm.next_matrix(mat)
        result.append(mat)
        prev = s
    return result


def _right(row, begin, mat):
    """行向量右乘嵌在后段的三角阵，只做两个所需行。"""
    dst = [0] * len(row)
    dst[:begin] = row[:begin]
    for scale, coeffs in zip(row[begin:], mat):
        if scale:
            for i, c in enumerate(coeffs, begin):
                dst[i] += scale * c
    return dst


def _dot(row, after):
    j = len(row) - len(after)
    return sum(row[:j]) + sum(a * b for a, b in zip(row[j:], after))


@lru_cache(128)
def panel(stack, first, groups):
    """一块所有系数，含在任意非末块可能用到的结尾。不保留整批大矩阵。"""
    keys = (0,) + stack + (first,)
    n = len(keys)
    mats = _matrices(keys)
    suffix = [() for _ in range(n + 1)]
    suffix[n - 1] = (1,)
    for k in range(n - 2, -1, -1):
        suffix[k] = cm.act(mats[k][: n - k], (1,) + suffix[k + 1])
    xrow = [0] * n + [1]
    yrow = [0] * (n + 1) + [1]
    start = n - groups
    answer = []
    end = None
    for k, (t, p) in enumerate(zip(keys, mats)):
        if k == start:
            w = suffix[k]
            end = _dot(xrow, w + (w[-1] + 1,))
        xrow = _right(xrow, k, p)
        yrow = _right(yrow, k, p)
        if k >= start:
            after = suffix[k + 1]
            x = _dot(xrow, after + (1,))
            y = _dot(yrow, after + (1, 1))
            answer.append((x, y, 2 * y - x - (t - 1) * (2 + sum(after))))
    return suffix[0][-1], tuple(reversed(answer)), end


def initial(t):
    h = 1 + (t + 1) * (t + 2) * (t + 6) // 6
    return (1, t + 2, h, h + 1)


def positive(x):
    return type(x) is int and x > 0


@dataclass(frozen=True, slots=True)
class Chain:
    """levels=(t1,...,tm,e) 严格递减，counts=(n1,...,nm) 正。"""

    levels: tuple[int, ...]
    counts: tuple[int, ...] = ()

    def __post_init__(self):
        if (
            len(self.levels) != len(self.counts) + 1
            or not all(map(positive, self.levels + self.counts))
            or any(a <= b for a, b in pairwise(self.levels))
        ):
            raise ValueError("两端需要严格递减的正级别，末纯级以外各给一个正重复数。")

    @property
    def m(self):
        return len(self.counts)

    @property
    def last(self):
        return self.levels[-1]

    @property
    def atoms(self):
        return 2 + 2 * (
            self.last + sum(d * n for d, n in zip(self.levels, self.counts))
        )

    @property
    def leaves(self):
        return 1 << self.m

    @property
    def size(self):
        return self.offset(self.leaves)

    def offset(self, k):
        return (
            4
            + 2 * k
            + 3 * sum(n * (k >> i) for i, n in enumerate(self.counts))
            + 3 * int(k == self.leaves)
        )

    @classmethod
    def path(cls, d, *branches):
        if (
            type(d) is not int
            or d < len(branches)
            or any(type(x) is not int or x < 0 for x in branches)
        ):
            raise ValueError("从 M[d] 开始的后续支号须为非负整数，至多再取 d 次")
        s = tuple(d + 1 - i for i, n in enumerate(branches) if n)
        return cls(s + (d + 1 - len(branches),), tuple(n for n in branches if n))

    def code(self):
        """BT 的次数表，宿主号用保留栈号。层数仍等于总重复数加一。"""
        z = 1 + sum(self.counts)
        h = (self.last, ())
        for t, n in reversed(tuple(zip(self.levels, self.counts))):
            for _ in range(n):
                z -= 1
                h = t - 1, (((z, (0, ())), (0, h)),)
        return ((), ((0, h),))

    @classmethod
    def from_bt(cls, b):
        if len(b) != 2 or b[0] or len(b[1]) != 1 or b[1][0][0]:
            raise ValueError("需要空根后仅一槽")
        d, v = b[1][0][1]
        z = 1
        levels = []
        counts = []
        while v:
            if len(v) != 1 or len(v[0]) != 2 or v[0][0] != (z, (0, ())) or v[0][1][0]:
                raise ValueError("内层须为本宿主首裸后向原根付款")
            if not levels or levels[-1] != d + 1:
                levels.append(d + 1)
                counts.append(0)
            counts[-1] += 1
            z += 1
            d, v = v[0][1][1]
        result = cls(tuple(levels + [d]), tuple(counts))
        if result.code() != b:
            raise ValueError("内列存在多余项")
        return result

    def span(self, k):
        if not 0 <= k < self.leaves:
            raise IndexError(k)
        r = ((k + 1) & -(k + 1)).bit_length()
        stack = tuple(
            self.levels[i + 1] for i in range(self.m - 1, -1, -1) if k >> i & 1
        )
        return stack, r

    def block(self, k):
        stack, groups = self.span(k)
        a, triples, closing = panel(stack, self.levels[0], groups)
        yield a
        shift = 0
        for i in range(groups):
            x, y, z = triples[i]
            n = 1 if i == self.m else self.counts[i]
            for _ in range(n):
                yield x + shift
                yield y + shift
                yield z + shift
                shift += z - a
        if k + 1 == self.leaves:
            yield shift + x + 1
        else:
            yield shift + closing

    def stream(self):
        yield from initial(self.levels[0])
        for k in range(self.leaves):
            yield from self.block(k)

    def y(self):
        return tuple(self.stream())

    def digit(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        if i < 4:
            return initial(self.levels[0])[i]
        left = 0
        right = self.leaves
        while right > left + 1:
            mid = (left + right) // 2
            if self.offset(mid) <= i:
                left = mid
            else:
                right = mid
        k = left
        j = i - self.offset(k)
        stack, groups = self.span(k)
        a, triples, closing = panel(stack, self.levels[0], groups)
        if not j:
            return a
        j -= 1
        shift = 0
        for t in range(groups):
            x, y, z = triples[t]
            n = 1 if t == self.m else self.counts[t]
            if j < 3 * n:
                return shift + (z - a) * (j // 3) + (x, y, z)[j % 3]
            shift += n * (z - a)
            j -= 3 * n
        if j:
            raise ArithmeticError(("位置超出本组", j))
        if k + 1 == self.leaves:
            return shift + x + 1
        return shift + closing

    @classmethod
    def from_y(cls, y):
        y = tuple(y)
        if len(y) < 9 or y[0] != 1 or not all(map(positive, y)):
            raise ValueError("Y 词没有所需的初段")
        cuts = [i for i in range(1, len(y)) if y[i] < y[i - 1]]
        if not cuts or cuts[0] != 4 or len(cuts) & (len(cuts) - 1):
            raise ValueError("下降处个数须为 2 的幂，首次下降应在零基位置 4")
        m = len(cuts).bit_length() - 1
        levels = [y[1] - 2]
        counts = []
        total = 0
        for i in range(m):
            u = 1 << i
            levels.append(y[cuts[u]] - 4)
            length = cuts[u] - cuts[u - 1] - 2
            if length % 3:
                raise ValueError("三元组的长度不符")
            counts.append(length // 3 - total)
            total = length // 3
        result = cls(tuple(levels), tuple(counts))
        if result.size != len(y) or any(a != b for a, b in zip(result.stream(), y)):
            raise ValueError("不符合此族的 Y 记录公式")
        return result
