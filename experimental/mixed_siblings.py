"""同根纯列和单裸末高的混合，整数码 2D、2D−1 代表 L_D、J_D。"""

from experimental import pure_siblings as ps
from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.graft_y import thin_power, thin_standard
from full.normal_y import normalize


def degree(a):
    return (a + 1) // 2


def header(a):
    u = ps.unit(degree(a))
    return u[:1] if a % 2 else u


def H(a, x):
    if a % 2:
        return a // 2, (((x, (0, ())),),)
    return a // 2, ()


def amount(a, x):
    return (((x, ()), (x, ())),) * (a // 2) + ((((x, ()),),) if a % 2 else ())


def raw(rows, cross=False):
    rows = ps.amounts(rows)
    if not ps.ordered(rows) or cross and rows[-1][1]:
        raise ValueError("取非增正数码和对应指数")
    y = (1, 2, 4)
    for a, v in rows:
        Z = header(a)
        y += Z + tuple(j + Z[0] - 1 for j in thin_power(v)[1:])
    if cross:
        y += (Z[0] + 2,)
    return y


def bform(rows, cross=False):
    rows = ps.amounts(rows)
    if not ps.ordered(rows) or cross and rows[-1][1]:
        raise ValueError
    b = [()]
    for a, v in rows:
        x = len(b)
        b.append(((0, amount(a, x)),))
        b.extend(ps.attach(x, v))
    if cross:
        b.append(((x, ()), (0, ())))
    return tuple(b)


def decode_syntax(t):
    if not bt_standard(t) or not t or t[0]:
        raise ValueError
    r = []
    i = 1
    end = False
    while i < len(t):
        if len(t[i]) != 1 or t[i][0][0]:
            raise ValueError
        v = t[i][0][1]
        if not v:
            raise ValueError
        a = 2 * len(v) - int(len(v[-1]) == 1)
        if v != amount(a, i):
            raise ValueError
        j = next(
            (j for j in range(i + 1, len(t)) if not t[j] or t[j][0][0] < i), len(t)
        )
        end = i + 2 == j == len(t) and t[-1] == ((i, ()), (0, ()))
        V = () if end else ps.inside(i, t[i + 1 : j])
        if not bt_standard(V):
            raise ValueError
        r.append((a, V))
        i = j
    if not r:
        raise ValueError
    return tuple(r), end


def parse(U, odd=False):
    rows = []
    end = False
    i = 0
    while i < len(U):
        f = U[i]
        D = f - 8
        g = ps.unit(D)
        a = 2 * D - int(odd or U[i : i + 4] != g)
        i += len(header(a))
        j = next((h for h in range(i, len(U)) if U[h] <= f), len(U))
        end = i + 1 == j == len(U) and U[i] == f + 2
        t = (1,) if end else (1,) + tuple(v + 1 - f for v in U[i:j])
        if not thin_standard(t):
            raise ValueError
        rows.append((a, oy.log_omega(t)))
        i = j
    return tuple(rows), end


def choices(t):
    if not t or not w.standard(t) or len(t) < 2:
        return
    for i, v in enumerate(t):
        if v != 4 or i + 1 == len(t) or t[i + 1] < 9:
            continue
        try:
            yield parse(t[i + 1 :])
        except (ValueError, TypeError, ArithmeticError):
            pass
    T = (1,) + t[t.index(2) :] if 2 in t else oy.thin(t)
    if len(T) < 3 or T[2] < 5:
        return
    for k in (0, 4):
        if k and len(T) < 6:
            continue
        A = T[2:] if not k else T[2:-4]
        try:
            r, e = parse(tuple(j + 4 for j in A), True)
            if k:
                if e:
                    continue
                d = T[-4] - 4
                if d < 1 or ps.Pure((d,)).raw()[2:] != T[-4:]:
                    continue
                r += ((2 * d, ()),)
            yield r, e
        except (ValueError, TypeError, ArithmeticError):
            pass


def build(bt, rows, cross=False, check=True):
    r = ps.amounts(rows)
    if bt:
        t = bform(r, cross)
        if check and not bt_standard(t):
            raise ValueError
        return t
    if check and not all(w.standard(v) for _, v in r):
        raise ValueError
    return normalize(raw(r, cross))


def read(bt, t):
    t = tuple(t)
    try:
        hits = [decode_syntax(t)] if bt else choices(t)
        for r, e in hits:
            if not r or not ps.ordered(r) or any(v >= t for _, v in r):
                continue
            if build(bt, r, e) == t:
                return r, e
    except (ValueError, TypeError, ArithmeticError, IndexError):
        pass
    return None


def translate(t, bside=False, convert=None):
    u = read(bside, t)
    if not u:
        raise ValueError
    r, e = u
    if convert is None:
        from full import calibrated

        convert = calibrated.invert if bside else calibrated.predict
    a = tuple((j, tuple(convert(v)) if v else ()) for j, v in r)
    z = build(not bside, a, e)
    if read(not bside, z) != (a, e):
        raise ValueError
    return z
