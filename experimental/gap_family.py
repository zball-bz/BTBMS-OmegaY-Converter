"""双向的有限形状与多项式族。见 gap_polynomial.md、gap_shapes.md。"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from functools import lru_cache
from itertools import accumulate, pairwise, product
from math import comb

from full import grades as gr
from full import weak_y as w

from . import grade_gap as gap
from . import graded_letters as g


def split(code):
    marks = sorted(gap.b_levels(code))
    label = {d: i for i, d in enumerate(marks)}
    return gap.move_bt(code, label.__getitem__), tuple(
        y - x - 1 for x, y in pairwise(marks[1:])
    )


def join(shape, widths):
    values = (0,) + tuple(accumulate((x + 1 for x in widths), initial=1))
    return gap.move_bt(shape, values.__getitem__)


def _point(x, n):
    x = tuple(x)
    if len(x) != n or any(type(v) is not int or v < 0 for v in x):
        raise ValueError(f"这里要求 {n} 个非负整数")
    return x


def indices(t, n):
    """全部 |a|≤n 的 t 维非负多重下标。"""
    if not t:
        yield ()
        return
    for k in range(n + 1):
        for r in indices(t - 1, n - k):
            yield (k,) + r


@dataclass(frozen=True, slots=True)
class Polynomial:
    size: int
    variables: int
    # (多重指标, N 项的系数向量)
    terms: tuple

    def __call__(self, x):
        x = _point(x, self.variables)
        y = [0] * self.size
        for a, c in self.terms:
            z = 1
            for m, k in zip(x, a):
                if k > m:
                    z = 0
                    break
                if k:
                    z *= comb(m, k)
            if z:
                for i, wgt in enumerate(c):
                    y[i] += wgt * z
        return tuple(y)

    def digit(self, j):
        return {a: c[j] for a, c in self.terms if c[j]}

    def degrees(self):
        return tuple(
            max((sum(a) for a, c in self.terms if c[j]), default=0)
            for j in range(self.size)
        )


def differences(n, count, evaluate):
    """完整三角网格上的逐方向前差分，不用拟合阈值。"""
    degree = n * (n - 1) // 2
    values = {i: evaluate(i) for i in indices(count, degree)}
    # 给所有其它坐标固定的向量做第 j 个变量的牛顿变换。
    for j in range(count):
        for z in indices(count - 1, degree):

            def at(k):
                return z[:j] + (k,) + z[j:]

            line = [values[at(i)] for i in range(degree + 1 - sum(z))]
            i = 0
            while line:
                values[at(i)] = line[0]
                line = [tuple(b - a for a, b in zip(c, d)) for c, d in pairwise(line)]
                i += 1
    entries = []
    for a, v in sorted(values.items()):
        if not any(v):
            continue
        if any(m < 0 or (m and sum(a) > j * (j + 1) // 2) for j, m in enumerate(v)):
            raise ArithmeticError(("多项式的正性或次数界失败", a, v))
        entries.append((a, v))
    return Polynomial(n, count, tuple(entries))


@dataclass(frozen=True, slots=True)
class Scheme:
    table: tuple
    holes: tuple
    shape: tuple
    floor: tuple
    # 用从零起的 BT 间隔序号，不包含固定的 0→1。
    positions: tuple

    @property
    def dimension(self):
        return len(self.holes)

    def y(self, x):
        x = _point(x, self.dimension)
        return w.decode(
            gap.shift_table(self.table, tuple(zip(self.holes, x))), check=False
        )

    @property
    def seed(self):
        return w.decode(self.table, check=False)

    def widths(self, x):
        x = _point(x, self.dimension)
        w0 = list(self.floor)
        for i, c in zip(self.positions, x):
            w0[i] += c
        return tuple(w0)

    def bt(self, x):
        return join(self.shape, self.widths(x))

    def locate(self, z):
        z = _point(z, len(self.floor))
        if any(
            j < i or j != i and q not in self.positions
            for q, (i, j) in enumerate(zip(self.floor, z))
        ):
            return None
        return tuple(z[i] - self.floor[i] for i in self.positions)

    def matches(self, code):
        t, z = split(code)
        return self.locate(z) if t == self.shape else None

    def polynomial(self):
        return differences(len(self.table), len(self.holes), self.y)

    def line(self, pos, base=None):
        if not 0 <= pos < self.dimension:
            raise ValueError("空档下标越界")
        if base is None:
            base = (0,) * self.dimension
        fixed = _point(base, self.dimension)

        def y(t):
            return self.y(fixed[:pos] + (fixed[pos] + t[0],) + fixed[pos + 1 :])

        return differences(len(self.table), 1, y)

    @classmethod
    def from_y(cls, y):
        """返回 (唯一代表, 原点的所有自由参数)。"""
        table = w.encode(tuple(y))
        levels = sorted(gap.y_levels(table))
        label, cuts = gap.pack(levels, lambda _: 2)
        rep = gap.move_y(table, label.__getitem__)
        seeds = tuple(
            s for s in range(2, max(label.values())) if s not in label.values()
        )
        a = {c.after - 1: c.size for c in cuts}
        params = tuple(a.get(k, 0) for k in seeds)
        t = _from_seed(rep, seeds)
        if t.y(params) != tuple(y):
            raise ArithmeticError("参数变换未复原 Y 词")
        return t, params


@lru_cache(maxsize=4096)
def _from_seed(rep, seeds):
    y = w.decode(rep, check=True)
    b = gr.encode(g.predict(y), check=False)
    shape, floor = split(b)
    actual = sorted(gap.b_levels(b))[2:]
    pos = tuple(bisect_left(actual, k) for k in seeds)
    if len(set(pos)) != len(seeds) or pos and pos[-1] >= len(actual):
        raise ArithmeticError(("两个不同的空档同像", y, actual, seeds))
    return Scheme(rep, seeds, shape, floor, pos)


def _free(region, j):
    return j in region.positions


def _meet(a, b):
    for j, (x, y) in enumerate(zip(a.floor, b.floor)):
        if x < y and not _free(a, j) or x > y and not _free(b, j):
            return False
    return True


def uncovered(families, dimension):
    """按有限的坐标端点测试已知单点与上区间的直积是否覆盖 N^dimension。"""

    @lru_cache(maxsize=None)
    def visit(available, j):
        if not available:
            return (0,) * (dimension - j)
        if any(
            all(not fam.floor[k] and _free(fam, k) for k in range(j, dimension))
            for fam in available
        ):
            return None
        marks = {0}
        for f in available:
            a = f.floor[j]
            marks.add(a)
            if not _free(f, j):
                marks.add(a + 1)
        for x in sorted(marks):
            meets = tuple(
                f
                for f in available
                if f.floor[j] == x or f.floor[j] < x and _free(f, j)
            )
            z = visit(meets, j + 1)
            if z is not None:
                return (x,) + z
        return None

    return visit(tuple(families), 0)


@dataclass(frozen=True, slots=True)
class Chart:
    shape: tuple
    families: tuple[Scheme, ...]

    @classmethod
    def build(cls, code):
        """由任意一个 BT 次数表求整个同形类的 Y 公式。"""
        shape, base = split(code)
        families = []
        while True:
            x = uncovered(families, len(base))
            if x is None:
                return cls(shape, tuple(families))
            probe = join(shape, x)
            y = g.invert(gr.decode(probe, check=True))
            new, v = Scheme.from_y(y)
            if (
                new.shape != shape
                or new.bt(v) != probe
                or new.locate(x) != v
                or any(_meet(a, new) for a in families)
            ):
                raise ArithmeticError(("交叉或起点不符", x, y))
            families.append(new)

    def invert(self, code):
        t, z = split(code)
        if self.shape != t:
            raise ValueError("表形不同")
        for f in self.families:
            x = f.locate(z)
            if x is not None:
                return f.y(x)
        raise ArithmeticError("形状表有缺口")

    def max_length(self):
        return max(len(f.table) for f in self.families)


def check(term, length=3):
    code = gap.parse_bt(term)
    chart = Chart.build(code)
    print("families", len(chart.families), "length", chart.max_length())
    for f in chart.families:
        print(f.floor, f.positions, f.holes, f.seed)
    n = 0
    for v in product(range(length), repeat=len(chart.families[0].floor)):
        t = join(chart.shape, v)
        y = chart.invert(t)
        b = gr.decode(t)
        assert y == g.invert(b) and g.predict(y) == b
        n += 1
    print("tested", n)
    return chart


if __name__ == "__main__":
    import sys

    check(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3)
