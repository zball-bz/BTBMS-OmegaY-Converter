"""两端共同的有限形状和独立参数。参见 grade_pair.md、record_family.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import pairwise

from full import grade_order_y as r

from . import gap_family as poly
from . import grade_gap as gap
from . import grade_pair as pair


def sparse(size, variables, evaluate):
    """恢复非负二项式系数。先在大点验零，再逐坐标下取，直到找到遗漏的极小下标。"""
    limit = size * (size - 1) // 2
    found = {}

    @lru_cache(maxsize=2048)
    def terms(x):
        v = tuple(evaluate(x))
        if len(v) != size:
            raise ArithmeticError("返回词长度改变")
        return v

    def residual(x):
        known = poly.Polynomial(size, variables, tuple(found.items()))
        z = tuple(a - b for a, b in zip(terms(x), known(x)))
        if any(i < 0 for i in z):
            raise ArithmeticError(("负的剩余系数", x, z))
        return z

    top = (limit,) * variables
    while any(residual(top)):
        v = list(top)
        for i in range(variables):
            lo = -1
            hi = limit
            while lo + 1 < hi:
                v[i] = (lo + hi) // 2
                if any(residual(tuple(v))):
                    hi = v[i]
                else:
                    lo = v[i]
            v[i] = hi
        a = tuple(v)
        c = residual(a)
        if (
            not any(c)
            or a in found
            or any(m and sum(a) > i * (i + 1) // 2 for i, m in enumerate(c))
        ):
            raise ArithmeticError(("不符合二项式级数的次数界或极小性", a, c))
        found[a] = c
    return poly.Polynomial(size, variables, tuple(sorted(found.items())))


def blocks(red, blue):
    """2r 表示 Y 记录次数，2s+1 表示 BT 实费级，列出所有极大连续段（含两端）。"""
    keys = sorted({2 * x for x in red} | {2 * x + 1 for x in blue})
    ans = []
    for p in keys:
        if not ans or ans[-1][1] + 1 < p:
            ans.append((p, p))
        else:
            ans[-1] = (ans[-1][0], p)
    if any(a == b for a, b in ans):
        raise ArithmeticError(("有孤立的次数", red, blue))
    return tuple(ans)


def _steps(s):
    return tuple(b - a for a, b in pairwise(sorted(s)[1:]))


def _project(s, starts):
    """从每个分界右方的首级求出它控制的单边空档。"""
    return tuple(sum(x < k for x in s) - 2 for k in starts)


def _locate(new, base, cuts):
    if len(new) != len(base):
        return None
    d = [a - b for a, b in zip(_steps(new), _steps(base))]
    indices = _project(base, cuts)
    if any(x < 0 or (x and i not in indices) for i, x in enumerate(d)):
        return None
    return tuple(d[i] for i in indices)


@dataclass(frozen=True, slots=True)
class Family:
    records: tuple
    code: tuple
    starts: tuple

    @property
    def dimension(self):
        return len(self.starts)

    @property
    def R(self):
        return pair.levels(self.records)

    @property
    def S(self):
        return gap.b_levels(self.code)

    @property
    def components(self):
        return blocks(self.R, self.S)

    def motion(self, x):
        return gap.expand(tuple(zip(self.starts, poly._point(x, self.dimension))))

    def table(self, x):
        return r.move(self.records, self.motion(x))

    def y(self, x, *, check=False):
        return pair.fill(self.table(x), check=check)

    def bt(self, x):
        return gap.move_bt(self.code, self.motion(x))

    def match_y(self, y):
        a = r.encode(tuple(y))
        x = _locate(pair.levels(a), self.R, self.starts)
        return x if x is not None and self.table(x) == a else None

    def match_bt(self, code):
        x = _locate(gap.b_levels(code), self.S, self.starts)
        return x if x is not None and self.bt(x) == code else None

    def polynomial(self, *, dense=False):
        """所有 Y 数位的非负二项式展开，默认只提取实际出现的多重指标。"""
        return (poly.differences if dense else sparse)(
            len(self.records), self.dimension, self.y
        )

    @classmethod
    def _reduce(cls, a, b):
        red, blue = pair.levels(a), gap.b_levels(b)
        components = blocks(red, blue)
        label = {0: 0}
        values = []
        starts = []
        for p, q in pairwise(sorted(red | blue)):
            edge = p in blue and q in red
            fixed = edge and q == p + 1
            needed = 1 + int(edge and not fixed)
            label[q] = label[p] + needed
            if not fixed:
                starts.append(label[q])
                values.append(q - p - needed)
        if len(starts) + 1 != len(components):
            raise ArithmeticError(("共同分段不唯一", red, blue))
        h = cls(r.move(a, label), gap.move_bt(b, label.__getitem__), tuple(starts))
        x = tuple(values)
        if h.table(x) != a or h.bt(x) != b:
            raise ArithmeticError("共同分段移位没有还原原来的两个表")
        return h, x

    @classmethod
    def from_y(cls, y, *, check=True):
        y = tuple(y)
        b = pair.predict(y, check=check)
        return cls._reduce(r.encode(y), b)

    @classmethod
    def from_bt(cls, b, *, check=True):
        y = pair.invert(b, check=check)
        return cls._reduce(r.encode(y), b)


def symbolic_bt(f):
    """逐层计算一基实际号和次数的仿射表达式，允许多重嵌套。"""

    def form(value):
        n, *rest = value
        out = [str(n)] if n else []
        for j, c in enumerate(rest, 1):
            if c:
                out.append((str(c) + "*" if c != 1 else "") + f"x{j}")
        return "+".join(out) or "0"

    def section(series, stack, start):
        out = []
        for i, c in enumerate(series):
            x = (start[0] + i,) + start[1:]
            fields = []
            for p, (d, tail) in c:
                value = form(stack[p])
                if d or tail:
                    e = d + bool(tail)
                    variable = tuple(int(e >= k) for k in f.starts)
                    value += "^"
                    if d:
                        host = form(x)
                        value += "(" + host + "," + host + ")"
                        if d > 1 or any(variable):
                            value += "{" + form((d,) + variable) + "}"
                    if tail:
                        next_number = (x[0] + d + 1,) + tuple(
                            a + b for a, b in zip(x[1:], variable)
                        )
                        value += section(tail, stack + [x], next_number)
                fields.append(value)
            out.append("(" + (",".join(fields) or "0") + ")")
            stack.append(x)
        return "".join(out)

    return section(f.code, [], (1,) + (0,) * f.dimension) if f.code else "∅"


def show_polynomial(p):
    """非零系数向量，每个下标下单独排出一行。"""
    from low.plain_y import _show_integer

    lines = []
    for a, c in p.terms:
        factors = [
            f"x{i}" if n == 1 else f"C(x{i},{n})" for i, n in enumerate(a, 1) if n
        ]
        lines.append(
            (" * ".join(factors) or "1")
            + " × ("
            + ",".join(map(_show_integer, c))
            + ")"
        )
    return "\n+ ".join(lines) or "∅"


def report(mode, text, *, polynomial=False, at=None, minimal=False):
    from low.plain_y import _integer, _show_integer, parse_y, show_y

    if minimal:
        from .grade_minimal import Minimal

        cls = Minimal
    else:
        cls = Family
    if mode == "family-y":
        f, x = cls.from_y(parse_y(text))
    elif mode == "family-bt":
        f, x = cls.from_bt(gap.parse_bt(text))
    else:
        raise ValueError("选择 family-y 或 family-bt")
    y = f.y(x, check=True)
    b = f.bt(x)
    seed = f.y((0,) * f.dimension, check=True)
    if f.match_y(y) != x or f.match_bt(b) != x:
        raise ArithmeticError("同一族两端还原的参数不一致")
    data = dict(
        mode=mode,
        exact=False,
        proof_status="draft",
        proof="experimental/record_family.md",
        roundtrip=True,
        status="两侧共同的次数参数，按两条方向复算，证明稿待复核",
        dimension=f.dimension,
        parameters=x,
        seed_y=show_y(seed),
        seed_bt=gap.format_bt(f.code),
        record_degrees=sorted(f.R),
        bt_grades=sorted(f.S),
        thresholds=f.starts,
        components=f.components,
        bt_formula=symbolic_bt(f),
        y=show_y(y),
        bt=gap.format_bt(b),
    )

    def params(x):
        return (
            ", ".join("x%d=%s" % (j, _show_integer(a)) for j, a in enumerate(x, 1))
            or "无自由参数"
        )

    note = [
        "共同代表  " + data["seed_y"] + "  ↔  " + data["seed_bt"],
        "本项参数  " + params(x),
    ]
    if minimal:
        blocked = tuple(f.motion(x)(t) for t in f.forbidden)
        data.update(
            proof="experimental/grade_minimal.md",
            minimal=True,
            forbidden=blocked,
            minimum_representatives=2 ** len(f.forbidden),
            component_units="联合记录与实费级",
        )
        note.append(
            "本项不许两侧同时拉开的次数  "
            + (", ".join(map(_show_integer, blocked)) or "无")
        )
        note.append(
            "同一记录形按共同改名所需的最少代表数  "
            + _show_integer(data["minimum_representatives"])
        )
    if f.dimension:
        note.append("BT 通式  " + data["bt_formula"])
    z = None
    if at is not None:
        if not at.strip() or at.strip() == "∅":
            z = ()
        else:
            s = at.replace("，", ",").split(",")
            if any(not v.strip().isascii() or not v.strip().isdecimal() for v in s):
                raise ValueError("--at 需要逗号分隔的非负整数")
            z = tuple(_integer(v.strip()) for v in s)
        t = f.bt(z)
        u = f.y(z, check=True)
        if pair.invert(t) != u or f.match_y(u) != z or f.match_bt(t) != z:
            raise ArithmeticError("新参数的换算不符")
        data["at"] = dict(parameters=z, y=show_y(u), bt=gap.format_bt(t))
        note.append(params(z) + "  " + show_y(u) + "  ↔  " + gap.format_bt(t))
    if polynomial:
        p = f.polynomial()
        if p(x) != y or p((0,) * f.dimension) != seed or z is not None and p(z) != u:
            raise ArithmeticError("二项式向量未复原原词")
        data.update(
            terms=[dict(index=a, coefficients=c) for a, c in p.terms],
            degrees=p.degrees(),
        )
        note.append("Y 通式（C 为二项式系数）\n" + show_polynomial(p))
    data["result"] = data["y"] + "  ↔  " + data["bt"] + "\n" + "\n".join(note)
    return data
