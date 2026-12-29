"""在纯列/单裸末高同胞以后再接一枚有闭材料的高度，或第一枚外根名。"""

from experimental import mixed_siblings as mx
from experimental.root_material import thin
from experimental.root_powers import K
from full import ordinal_y as oy
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy


def crown(rows, d):
    return mx.raw(rows) + (d + 9, d + 14, d + 16)


def root(rows, d):
    T = mx.bform(rows)
    x = len(T)
    return T + (((0, K(x, x) * d + K(x, 0)),),)


def install(rows, d, V):
    T = mx.bform(rows)
    x = len(T)
    W = tuple(c or ((x, ()),) for c in _copy(V, 0, x + d + 1))
    return T + (((0, K(x, x) * d + W),),)


def material(rows, d, a):
    return mx.raw(rows) + (d + 9,) + tuple(k + d + 13 for k in a)


def upper(bt, rows, d):
    return root(rows, d) if bt else normalize(crown(rows, d))


def build(bt, rows, d, payload=None):
    r = mx.ps.amounts(rows)
    if not mx.ps.ordered(r) or type(d) != int or d < 0 or r[-1][0] < 2 * d + 2:
        raise ValueError("前段必须全高于新根孩子")
    mx.build(bt, r)
    U = upper(bt, r, d)
    if payload is None:
        T = U
    else:
        if payload >= U:
            raise ValueError("达到第一枚外名")
        if payload and not (bt_standard if bt else w.standard)(payload):
            raise ValueError("要用标准实参")
        T = (
            install(r, d, payload if any(payload) else ((),) + payload)
            if bt
            else normalize(material(r, d, thin(payload)))
        )
    if not (bt_standard if bt else w.standard)(T):
        raise ValueError
    return T


def syntax(t):
    if len(t) < 3 or not t[-1] or len(t[-1]) != 1 or t[-1][0][0]:
        return
    x = len(t) - 1
    h = t[-1][0][1]
    d = next((j for j, c in enumerate(h) if c != ((x, ()), (x, ()))), len(h))
    if d == len(h):
        return
    z = mx.read(True, t[:-1])
    if not z or z[1]:
        return
    if h[d:] == (((x, ()), (0, ())),):
        yield z[0], d, None
    elif h[d] == ((x, ()),):
        v = _copy(
            tuple(() if c == ((x, ()),) else c for c in h[d:]), x + d + 1, -x - d - 1
        )
        yield z[0], d, v if any(v) else v[:-1]


def finish(parts, slot, down):
    f = slot[0]
    d = f - (5 if down else 9)
    if d < 0 or not parts or not mx.ps.ordered(parts) or parts[-1][0] < 2 * d + 2:
        return
    base = f + (3 if down else 5)
    tail = slot[1:]
    if tail == (base, base + 2):
        yield parts, d, None
    s = tuple(j - base + 1 for j in tail)
    if not s or min(s) >= 1 and s[0] == 1 and oy.is_thin(s):
        yield parts, d, normalize(s)


def guesses(t):
    if len(t) < 3 or 1 in t[1:] or not w.standard(t):
        return
    for b, F in enumerate(t):
        if F != 4:
            continue
        for i in range(b + 2, len(t)):
            if t[i] < 9 or t[i] > t[b + 1] or i + 1 < len(t) and t[i + 1] != t[i] + 5:
                continue
            try:
                r, e = mx.parse(t[b + 1 : i])
                if not e:
                    yield from finish(r, t[i:], False)
            except (ValueError, ArithmeticError, IndexError):
                continue
    T = (1,) + t[t.index(2) :] if 2 in t else oy.thin(t)
    for i in range(3, len(T)):
        if T[i] < 5 or T[i] > T[2] or i + 1 < len(T) and T[i + 1] != T[i] + 3:
            continue
        try:
            r, e = mx.parse(tuple(j + 4 for j in T[2:i]), True)
            if not e:
                yield from finish(r, T[i:], True)
        except (ValueError, ArithmeticError, IndexError):
            continue


def read(bt, t):
    t = tuple(t)
    try:
        for r, d, u in (syntax if bt else guesses)(t):
            if any(v >= t for _, v in r) or u and u >= t:
                continue
            try:
                if build(bt, r, d, u) == t:
                    return r, d, u
            except (ArithmeticError, ValueError, IndexError):
                continue
    except (ValueError, IndexError, ArithmeticError):
        pass
    return None


def translate(t, bside=False, convert=None):
    z = read(bside, t)
    if not z:
        raise ValueError("未匹配")
    r, d, u = z
    if convert is None:
        from full import calibrated as c

        convert = c.invert if bside else c.predict
    v = tuple((j, convert(y) if y else ()) for j, y in r)
    a = convert(u) if u else u
    q = build(not bside, v, d, a)
    if read(not bside, q) != (v, d, a):
        raise ValueError("原生规范化没有保留规定段")
    return q
