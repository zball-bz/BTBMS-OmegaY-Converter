"""每一行允许任意多份整段闭附高的同根栈，见 root_levels.md。

内部统一键为 (双宿主次数, 内项)。在 BT 侧内项是标准 BT 森林，在
Y 侧是标准 Y 数字串。空内项表示纯次数。输入输出的父号都从 0 起。
"""

from functools import lru_cache

from full import blocks, graft_y, strong
from full import polynomial_y as poly
from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low import bridge
from low.native_bt import _copy

from . import fan_epsilon as fe
from . import root_family as family
from . import root_stack as stack
from . import strong_crown
from .high_roots import _need

ZERO = (0, ())
I = ((),)
R = (1, 2)


def levels(rows):
    """允许用整数 d 简写 (d,())，明写的内项需为相应一侧的元组。"""
    rows = tuple(tuple((x, ()) if type(x) is int else x for x in r) for r in rows)
    _need(rows and all(r for r in rows), "行不能为空")
    _need(
        all(
            type(d) is int and d >= 0 and isinstance(z, tuple)
            for r in rows
            for d, z in r
        ),
        "键须由自然数与森林组成",
    )
    _need(all(k >= t for r in rows for k, t in zip(r, r[1:])), "本行的键必须不增")
    _need(
        all(r[-1][0] > 0 and not r[-1][1] for r in rows[:-1]),
        "进入下一层须有正的纯末次",
    )
    _need(
        all(a >= b for a, b in zip(rows, rows[1:]))
        and (len(rows) == 1 or rows[-2] > rows[-1]),
        "行序不增且末处须严格下降",
    )
    return rows


def rename(rows, convert):
    replacements = {z: convert(z) for z in {z for r in rows for d, z in r if z}}
    return levels(
        tuple(tuple((d, replacements.get(z, ())) for d, z in r) for r in rows)
    )


def _height(x, key):
    d, z = key
    return stack._delta(x, d) + tuple(c or ((x, ()),) for c in _copy(z, 0, x + d + 1))


def bt(rows):
    """内项用 BT 森林传入。本函数只造表，内项支撑另验。"""
    rows = levels(rows)
    x = 1 + sum(r[-1][0] for r in rows[:-1])
    col = None
    for r in reversed(rows):
        d = r[-1][0]
        if col is None:
            H = _height(x, r[-1])
        else:
            x -= d
            H = stack._delta(x, d - 1) + (((x, ()),) + col,)
        col = tuple((0, _height(x, k)) for k in r[:-1]) + ((0, H),)
    return ((), col)


def read_bt(t):
    _need(len(t) == 2 and not t[0] and t[1], "需要两列单根表")
    x = 1
    row = t[1]
    out = []
    while row:
        body = []
        for i, (q, H) in enumerate(row):
            _need(q == 0, "每笔都应付给旧名 0")
            d = 0
            while H[d : d + 1] == stack._delta(x, 1):
                d += 1
            if d == len(H):
                body.append((d, ()))
            elif H[d] == ((x, ()),):
                z = _copy(
                    tuple(() if c == ((x, ()),) else c for c in H[d:]), 0, -x - d - 1
                )
                _need(
                    _height(x, (d, z)) == H and all(p >= 0 for c in z for p, _ in c),
                    "闭段越号",
                )
                body.append((d, z))
            else:
                _need(
                    len(H) == d + 1
                    and H[d]
                    and H[d][0] == (x, ())
                    and i + 1 == len(row),
                    "开放行必须终结本层",
                )
                body.append((d + 1, ()))
                x += d + 1
                row = H[d][1:]
                break
        else:
            return levels(tuple(out) + (tuple(body),))
        out.append(tuple(body))
    raise ValueError("空的开放行")


def _event(a, d):
    return wy.extend((), a, d)


def _add(table, pp, digits, c):
    # 在显式实地址很多或含大次数时切换到多项式质量公式。
    if (
        (not pp or isinstance(pp[-1], wy.Profile))
        and all(not h or h[0][2] <= 6 for h in c)
        and sum(len(pp[i].available) + 1 for i, h in enumerate(c) if h) < 4000
    ):
        return wy._profile(pp, c, digits[-1])
    return poly.Profile(table, digits)


@lru_cache(maxsize=384)
def _known(y):
    if not y:
        return (), ()
    i = len(y) - 1 if len(y) < 100 else 64 * ((len(y) - 1) // 64)
    if i > 12000:
        i = 0
    a, p = _known(y[:i])
    table = list(a)
    pp = list(p)
    for j in range(i, len(y)):
        c = wy._read(pp, y[j])
        table.append(c)
        pp.append(_add(table, pp, y[: j + 1], c))
    return tuple(table), tuple(pp)


def _direct(q, a, d):
    return q[a] + _known(q[: a + 1])[1][a].mass(_event(a, d))


def _crop(q, g, pos=0):
    table, pp = _known(q)
    c = table[-1]
    r = c[:pos] + tuple(min(v, g) for v in c[pos:])
    return q[:-1] + (wy._save(pp[:-1], r, True),)


def _enter(q, a):
    return _crop(q, _event(a, 0))


def _bare(q, a):
    if a + 1 == len(q):
        return q + (_direct(q, a, 0),)
    g = wy.peak(_known(q[: a + 1])[0][-1])
    return _crop(q, g, a + 1)


def _cap(q):
    table, pp = _known(q)
    c = table[-1]
    g = wy.peak(c)
    b = max(i for i, v in enumerate(c) if v)
    x = q[-1]
    low = x - q[b]
    f = x + pp[-1].mass(g)
    n = 2 * f - x
    return q + (f, n), n + low


def _advance(q, a, head):
    # head 已含新缝。只搬入原来 a 以后、直付以前的部分。
    m = len(head) - 1
    if a + 1 == len(q):
        return head, m
    table, pp = _known(head)
    A = list(table)
    P = list(pp)
    y = list(head)
    for i in range(a + 1, len(q)):
        c = wy._copy(P, A, table[i], a, m - a)
        val = wy._save(P, c)
        y.append(val)
        A.append(c)
        if i + 1 < len(q):
            P.append(_add(A, P, y, c))
    return tuple(y), m


def _pure(q, a, d):
    return _advance(q, a, q + (_direct(q, a, d),))


@lru_cache(maxsize=2048)
def thin(y):
    if 2 in y:
        z = (1,) + y[y.index(2) :]
        if strong.standard(z) and strong_crown.crown(z, check=False) == y:
            return z
    return family._thin(y)


@lru_cache(maxsize=1024)
def inside(v):
    """标准 Y 内项的薄表示。纯有限的情形扣除一枚根。"""
    z = blocks.pack_y(thin(q) for q in blocks.split_y(v, check=False))
    return z if any(u > 1 for u in z) else z[1:]


def _paid(q, a, d, v, last):
    f = _direct(q, a, d + 1)
    b = 2 * f - q[a]
    y = q + (f,) + tuple(b + i - 1 for i in inside(v))
    if last:
        return y
    return _advance(q, a, y + (b - 1,))


def raw(rows, *, _resume=None, _frames=None):
    """以标准 Y 为各个内项，生成相对标准候选。调用方检查内项支撑。"""
    rows = levels(rows)
    if rows == ((ZERO,),):
        return R
    Q = R
    A = ()
    H = None
    start = 0
    if _resume is not None:
        start, Q, H, A = _resume
    for j in range(start, len(rows)):
        r = rows[j]
        old = rows[j - 1] if j else ()
        pending = not j
        seq = []
        a = 1
        q = Q
        for i, key in enumerate(r):
            d, v = key
            final = i + 1 == len(r)
            end = final and j + 1 == len(rows)
            short = final and j + 2 == len(rows) and rows[-1] == (ZERO,)
            if not pending:
                a = A[i]
                if key == old[i] and not final:
                    seq.append(a)
                    continue
                if key == old[i] and not v and not short:
                    seq.append(a)
                    X = _crop(Q + (H,), _event(a, d))
                    break
                q = _enter(Q + (H,), a)
                pending = True
            seq.append(a)
            if short:
                f = _direct(q, a, d)
                b = 2 * f - q[a]
                return q + (f, b, b + 2)
            if v:
                w = _paid(q, a, d, v, final)
                if final:
                    return w
                q, a = w
            elif not d:
                if final:
                    return _bare(q, a)
                if i or j:
                    q, a = _pure(q, a, 0)
            else:
                olda = a
                q, a = _pure(q, a, d)
                if final:
                    X = _crop(q, _event(olda, d))
                    break
        Q, H = _cap(X)
        if _frames is not None:
            _frames.append((j + 1, Q, H, tuple(seq)))
        if end:
            return Q + (H + 1,)
        A = seq
    raise ValueError("根部栈没有终结")


def _body_value(z, m):
    s = tuple(y - m + 1 for y in z)
    if all(t == 1 for t in s):
        return (1,) * (len(s) + 1)
    chunks = blocks.split_y(s, check=False)
    _need(all(graft_y.thin_standard(c) for c in chunks), "附高内的幂不是相对标准薄词")
    return blocks.pack_y(normalize(c) for c in chunks)


def _read_y(y, *, resume=None, _trace=None):
    if y == R:
        return ((ZERO,),)
    _need(y[:2] == R, "需要相对强词")
    Q = R
    A = ()
    rows = ()
    H = None
    if resume is not None:
        rows, Q, H, A = resume
    while len(y) > len(Q):
        stop = False
        card = []
        seq = []
        if not rows:
            q = Q
            a = 1
        else:
            old = rows[-1]
            v = y[len(Q)]
            for a, key in zip(A, old):
                q = _enter(Q + (H,), a)
                if card and len(y) == len(q) and _bare(q, a) == y:
                    return rows + (tuple(card) + (ZERO,),)
                if q[-1] == v:
                    break
                card.append(key)
                seq.append(a)
                if not key[1]:
                    X = _crop(Q + (H,), _event(a, key[0]))
                    if X[-1] == v:
                        stop = True
                        break
            else:
                raise ValueError("找不到本层的降档处")
        while not stop:
            if _trace is not None and card:
                _trace.append(rows + (tuple(card) + (ZERO,),))
            j = len(q)
            if j == len(y) and card and _bare(q, a) == y:
                return rows + (tuple(card) + (ZERO,),)
            _need(y[:j] == q and j < len(y), "探测的前缀不符")
            f = y[j]
            d = f - _direct(q, a, 0)
            _need(d >= 0, "直付的次数为负")
            seq.append(a)
            if d == 0:
                if not card and not rows:
                    card.append(ZERO)
                    seq.insert(0, a)
                card.append(ZERO)
                if j + 1 == len(y):
                    return rows + (tuple(card),)
                q, a = _pure(q, a, 0)
                continue
            m = 2 * f - q[a]
            if j + 1 == len(y) or y[j + 1] <= m:
                k = j + 1
                while k < len(y) and y[k] >= m:
                    k += 1
                if k == len(y) and y[j + 1 :] == (m, m + 2):
                    return rows + (tuple(card) + ((d, ()),), (ZERO,))
                body = _body_value(y[j + 1 : k], m)
                card.append((d - 1, body))
                if k == len(y):
                    return rows + (tuple(card),)
                q, a = _paid(q, a, d - 1, body, False)
            else:
                card.append((d, ()))
                from_a = a
                q, a = _pure(q, a, d)
                _need(len(y) >= len(q), "纯档后段未读完")
                if len(q) == a + 1:
                    stop = len(y) > len(q) and y[len(q)] < _direct(q, a, 0)
                else:
                    stop = len(y) > len(q) and y[len(q) - 1] < q[-1]
                if stop:
                    X = _crop(q, _event(from_a, d))
        rows = rows + (tuple(card),)
        A = tuple(seq)
        Q, H = _cap(X)
        _need(y[: len(Q)] == Q, "三点组不符")
        if y[len(Q) :] == (H + 1,):
            return rows
    raise ValueError("栈末没有可读的标记")


def read_raw(y):
    y = tuple(y)
    rows = levels(_read_y(y))
    _need(raw(rows) == y, "复写结果不是输入词")
    return rows


def _earlier(u, upper):
    _need(u < upper, "内项未严格降低")
    return u


@lru_cache(maxsize=8192)
def _to_y(t):
    if t <= bridge.BT_MAX:
        return bridge.from_BT(t)
    if not fe.is_epsilon(t):
        return family._nonatom(t, "bt", "y", _to_y)
    rows = read_bt(t)
    z = raw(rename(rows, lambda v: _to_y(_earlier(v, t))))
    return strong_crown.crown(z, check=False)


@lru_cache(maxsize=8192)
def _to_bt(y):
    if y <= bridge.Y_MAX:
        return bridge.to_BT(y)
    if 1 not in y[1:]:
        try:
            rows = read_raw(stack._unpack(y))
        except (ValueError, IndexError):
            pass
        else:
            return bt(rename(rows, lambda v: _to_bt(_earlier(v, y))))
    return family._nonatom(y, "y", "bt", _to_bt)


def to_y(t, *, check=True):
    if check:
        _need(bt_standard(t), "需要真标准 BT 森林")
    y = _to_y(t)
    if check:
        _need(wy.standard(y) and _to_bt(y) == t, "Y 侧未通过核对")
    return y


def to_bt(y, *, check=True):
    y = tuple(y)
    if check:
        _need(wy.standard(y), "需要标准 Y 词")
    t = _to_bt(y)
    if check:
        _need(bt_standard(t) and _to_y(t) == y, "BT 侧未通过核对")
    return t


def expand(rows, n):
    """正纯次数的普通步，或末外根的直接宿主特殊步。参数用 BT 表示。"""
    rows = levels(rows)
    _need(type(n) is int and n >= 0, "份数须为自然数")
    r = rows[-1]
    d, z = r[-1]
    if not z:
        _need(d > 0, "裸父的下降要回到外根")
        return levels(rows[:-1] + (r,) * n + (r[:-1] + ((d - 1, ()),),))
    _need(n > 0 and not z[-1], "特殊步输入要以一枚空根为内项结尾，且份数为正")
    k = n + int(len(rows) == len(r) == 1)
    return levels(rows[:-1] + (r[:-1] + ((d, z[:-1]),) * k,))
