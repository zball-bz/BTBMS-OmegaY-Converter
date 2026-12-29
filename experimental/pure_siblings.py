"""同一空根的非增纯次数列，允许每一列另挂自己的单裸弱尾。"""

from dataclasses import dataclass

from experimental.pure_rows import Pure
from experimental.root_powers import attach, inside
from full import grades as gr
from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize


def unit(D):
    """D 是正的双宿主次数。每组的四个数取实际 Y 值。"""
    if type(D) != int or D < 1:
        raise ValueError("次数须为正整数")
    d = D - 1
    h = 1 + (d + 2) * (d + 3) * (d + 7) // 6
    f = d + 9
    g = f + h + d + 5
    t = 2 * g - f - 2 * d
    return f, g, t, t + d + 6


def amounts(rows):
    return tuple((r, ()) if type(r) == int else r for r in rows)


def ordered(rows):
    return (
        bool(rows)
        and all(type(d) == int and d > 0 and isinstance(v, tuple) for d, v in rows)
        and all(a >= b for a, b in zip(rows, rows[1:]))
    )


def raw(rows, cross=False):
    rows = amounts(rows)
    if not ordered(rows) or cross and rows[-1][1]:
        raise ValueError("需要非增正次数和指数，转父前只用无尾的末列")
    y = (1, 2, 4)
    for D, v in rows:
        z = unit(D)
        y += z + tuple(j + z[0] - 1 for j in thin_power(v)[1:])
    if cross:
        y += (z[0] + 2,)
    return y


def make_bt(rows, cross=False):
    rows = amounts(rows)
    if not ordered(rows) or cross and rows[-1][1]:
        raise ValueError("次序或转父条件不合")
    b = [()]
    for D, v in rows:
        x = len(b)
        b.append(((0, (((x, ()), (x, ())),) * D),))
        b.extend(attach(x, v))
    if cross:
        b.append(((x, ()), (0, ())))
    return tuple(b)


def normal(rows, cross=False):
    rows = amounts(rows)
    y = raw(rows, cross)
    D = rows[0][0]
    t = Pure((D,)).y()
    if len(y) > 7:
        t += y[2:]
    if w.standard(t):
        return t
    return normalize(y)


def build(bt, rows, cross=False, check=True):
    rows = amounts(rows)
    valid = bt_standard if bt else w.standard
    if check and not all(valid(v) for D, v in rows):
        raise ValueError("实参须在本侧标准")
    u = (make_bt if bt else normal)(rows, cross)
    if check:
        if not valid(u):
            raise ValueError("该组在本侧不是标准词")
        if (from_bt if bt else from_y)(u) != (rows, cross):
            raise ValueError("规范化后不再保留给定的各组")
    return u


def from_bt(t):
    if not t or t[0]:
        raise ValueError
    i = 1
    out = []
    cross = False
    while i < len(t):
        a = t[i]
        if len(a) != 1 or a[0][0] != 0:
            raise ValueError
        h = a[0][1]
        if not h or h != (((i, ()), (i, ())),) * len(h):
            raise ValueError
        j = next(
            (l for l in range(i + 1, len(t)) if not t[l] or t[l][0][0] < i), len(t)
        )
        cross = bool(i + 2 == j == len(t) and t[-1] == ((i, ()), (0, ())))
        v = () if cross else inside(i, t[i + 1 : j])
        if not bt_standard(v):
            raise ValueError
        out.append((len(h), v))
        i = j
    if not out:
        raise ValueError
    return tuple(out), cross


def from_y(t):
    if len(t) < 9:
        raise ValueError
    D = t[1] - 2
    if t[:9] != Pure((D,)).y():
        raise ValueError
    if len(t) == 9:
        return ((D, ()),), False
    if t[9] != 4:
        raise ValueError
    i = 10
    out = []
    cross = False
    while i < len(t):
        f = t[i]
        j = f - 8
        if t[i : i + 4] != unit(j):
            raise ValueError
        i += 4
        h = next((l for l in range(i, len(t)) if t[l] <= f), len(t))
        cross = i + 1 == h == len(t) and t[i] == f + 2
        a = (1,) + tuple(n + 1 - f for n in t[i:h]) if not cross else (1,)
        if not thin_standard(a):
            raise ValueError
        v = oy.log_omega(a)
        out.append((j, v))
        i = h
    if not out:
        raise ValueError
    return tuple(out), cross


def read(bt, t):
    t = tuple(t)
    try:
        r, end = (from_bt if bt else from_y)(t)
        if any(v >= t for d, v in r):
            return None
        if build(bt, r, end) != t:
            return None
        return r, end
    except (TypeError, IndexError, ValueError, ArithmeticError):
        return None


def translate(t, bside=False, convert=None):
    a = read(bside, t)
    if not a:
        raise ValueError("未识别为纯双列的同根组合")
    if convert is None:
        from full import calibrated

        convert = calibrated.invert if bside else calibrated.predict
    r, end = a
    u = tuple((j, tuple(convert(v)) if v else ()) for j, v in r)
    z = build(not bside, u, end)
    if read(not bside, z) != (u, end):
        raise ValueError("标准化后的形状未通过反查")
    return z


@dataclass(frozen=True)
class Group:
    """只重复根列的版本，参数可直接写成正整数的弱降串。"""

    grades: tuple

    def __post_init__(self):
        if not ordered(amounts(self.grades)) or not all(
            type(x) == int for x in self.grades
        ):
            raise ValueError("需要非空弱降正次串")

    @property
    def m(self):
        return len(self.grades)

    @property
    def d(self):
        return self.grades[-1] - 1

    def raw(self):
        return raw(self.grades)

    def form(self):
        return ((),) + tuple(((0, (D, ())),) for D in self.grades)

    def bt(self):
        return gr.decode(self.form())

    def y(self):
        return normal(self.grades)

    @classmethod
    def read(cls, t, bt=False):
        a = read(bt, t)
        if not a or a[1] or any(v for j, v in a[0]):
            raise ValueError
        return cls(tuple(j for j, v in a[0]))
