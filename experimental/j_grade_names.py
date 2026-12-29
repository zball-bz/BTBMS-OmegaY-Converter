"""混合正次树末列的高次早名及其直接识别。见 j_grade_names.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import graded_trees as graded
from . import j_grade_caps as caps
from . import j_grade_words as plain
from .chain_probe import _delta, _direct
from .j_exterior import _mixed, _path
from .j_mixed_rows import _write
from .j_trees import price
from .reverse_open import _need


def _grade(b):
    _need(
        len(b) > 1 and b[0] == () and all(len(c) == 1 and c[0][1] for c in b[1:]),
        "需要单根正次数混合树",
    )
    d = len(b[-1][0][1]) - 1
    _need(
        d >= 1 and all(len(c[0][1]) > d for c in b[1:]),
        "本算法要求末等级至少为 2 且为全树最小",
    )
    graded.shape(b)
    return d


def _target(b, n, q, previous=(), d=None):
    x = len(b) - 1
    p = b[-1][0][0]
    if d is None:
        d = _grade(b)
    H = _delta(x) * (d - 1) + (((x, ()), (q, ())),)
    return b[:-1] + (
        tuple((p, _delta(x) * i) for i in previous + (d,) * n) + ((p, H),),
    )


def _places(b, raw, a):
    W = wy.rows(raw, check=False)
    coords = {0: 1}
    r = len(raw) - 2
    h = wy.extend((), a, 0)
    for q in reversed(_path(b)[1:]):
        r = next((j for g, j in W[r] if g == h), None)
        _need(r is not None, "没有读到右路祖先的底行位置")
        coords[q] = r
    return coords


def _crop(v, h, low):
    W = list(wy.rows(v, check=False))
    last = W[-1]
    j = next((i for i, (g, p) in enumerate(last) if g == h), None)
    k = next((i for i, (g, p) in enumerate(last) if g == low), None)
    _need(j is not None and k is not None and j <= k, "缺少截断位置")
    if k + 1 < len(last):
        W[-1] = wy.rows(v[:-1] + (v[-1] - 1,), check=False)[-1]
        W.append(last[: j + 1])
    else:
        W[-1] = last[: j + 1]
    return W


def _stage(b, previous, d):
    u = graded.raw(b)
    i = 0
    while i < len(previous):
        j = i + 1
        while j < len(previous) and previous[j] == previous[i]:
            j += 1
        e = previous[j] if j < len(previous) else d
        u = _write(u, j - i, b[-1][0][0] == 0, e + 1)
        i = j
    return u


def _open(b, n, q, previous=(), d=None):
    if d is None:
        d = _grade(b)
    p = b[-1][0][0]
    raw = _stage(b, previous, d)
    start = wy.rows(raw, check=False)[-1][-1][1]
    w = len(raw) - 1 - start
    a = start + n * w
    g = wy.extend((), a, d)
    if not q:
        v = wy.step(raw, n, check=False)
        if p:
            low = wy.extend((), a, 0)
            W = _crop(v, low, low)
        else:
            W = list(wy.rows(v, check=False))
        _direct(W, a, g)
        return W, 1
    v = wy.step(raw, n + 1, check=False)
    loc = _places(b, raw, start)
    _need(q in loc, "早名不在右路")
    dest = loc[q] + (n + 1) * w
    stop = g if q == p else wy.extend(g, dest, 0)
    W = _crop(v, stop, wy.extend((), a + w, 0))
    if q != p:
        _direct(W, dest, g)
    return W, dest


def _entry(b, n, q, previous=(), d=None):
    if d is None:
        d = _grade(b)
    W, dest = _open(b, n, q, previous, d)
    v = _mixed(W, dest)
    y = graded.invert(b)
    if 2 in y[1:]:
        return y[: y.index(2, 1)] + v[1:]
    f = (
        plain._generate(b, previous + (d,) * (n + 1))
        if previous or n
        else _write(y, 0, True, d)
    )
    return f + (f[-1] + 1,) + v[1:]


def pair(b, n, q, *, previous=(), grade=None):
    """给上盖、较高档正次数、末档次数、同档笔数、旧名，返回 BT 式和标准 Y 候选。"""
    _need(type(n) is int and n >= 0 and type(q) is int and q >= 0, "要求非负整数")
    _need(bt_standard(b), "需要标准上盖")
    peak = _grade(b)
    previous = tuple(previous)
    d = peak if grade is None else grade
    _need(
        type(d) is int
        and 1 <= d <= peak
        and all(type(k) is int and k > d for k in previous),
        "末档或较高次数不符",
    )
    _need(
        (previous or (d,))[0] == peak
        and all(a >= c for a, c in zip(previous, previous[1:])),
        "首档或降档顺序不符",
    )
    _need(q in _path(b), "早名须为末点在首父链上的严格祖先")
    t = _target(b, n, q, previous, d)
    y = _entry(b, n, q, previous, d)
    _need(bt_standard(t) and wy.standard(y), "未通过原生标准性")
    return t, y


def _spec(t):
    x = len(t) - 1
    p, h = t[-1][-1]
    d = len(h)
    _need(d and h[:-1] == _delta(x) * (d - 1), "附高前部不是双宿主串")
    c = h[-1]
    _need(
        len(c) == 2 and c[0] == (x, ()) and not c[1][1] and c[1][0] < x,
        "末端不是一个早名",
    )
    lev = tuple(len(g) for _, g in t[-1][:-1])
    _need(all(a >= b for a, b in zip(lev, lev[1:] + (d,))), "次数未按弱降排列")
    peak = lev[0] if lev else d
    b = t[:-1] + (((p, price(peak + 1, x)),),)
    q = c[1][0]
    n = lev.count(d)
    prev = lev[: len(lev) - n]
    _need(_target(b, n, q, prev, d) == t, "先前的费用不是同父双宿主串")
    return b, n, q, prev, d


def invert(t):
    """从可识别的高次费用末列直接编写 Y。"""
    if len(t) >= 2 and t[-1] and t[-1][-1][1]:
        x = len(t) - 1
        h = t[-1][-1][1]
        c = h[-1]
        if len(c) == 2 and c[0] == (x, ()) and c[1][0] < x:
            b, n, q, prev, d = _spec(t)
            return pair(b, n, q, previous=prev, grade=d)[1]
    return caps.invert(t)


def _read(y, max_nodes):
    i = next((j for j in range(2, len(y)) if y[j] == 2), None)
    _need(i is not None, "缺少虚根")
    v = (1,) + y[i:]
    _need(len(v) >= 5, "尾段不完整")
    R = wy.rows(v, check=False)
    _need(len(R[-1]) == 2 and R[-3], "末端没有两行混合孩子")
    _need(
        R[-2]
        and R[-2][0][1] == len(R) - 3
        and R[-2][1:] == R[-3][1:]
        and R[-1][0][1] == len(R) - 2,
        "副列和末孩子不匹配",
    )
    h, _ = R[-3][-1]
    t = wy.root(h)
    d = wy.degree(h)
    dest = R[-1][1][1]
    _need(d > 0 and len(h) == 2 and t >= 1, "主列末标格式不符")
    if dest == 1:
        low = plain.predict(normalize(v[:-2]), max_nodes=max_nodes)
        q = 0
        n = 0
    else:
        j = next(
            (
                j
                for j in range(t + 1, len(v))
                if R[j] and R[j][-1][0] == h and all(k == t for _, k in R[j])
            ),
            None,
        )
        _need(j is not None, "缺少最后一次降低接缝")
        w = j - t
        a = t
        n = 0
        while (
            a > 1
            and R[a]
            and wy.degree(R[a][-1][0]) == d
            and all(k == a - w for _, k in R[a])
        ):
            a -= w
            n += 1
        U = v[: a + w] + (v[a + w] + 1,)
        low = plain.predict(normalize(U), max_nodes=max_nodes)
        _need(low and low[-1], "未还原出较早的末列")
        compressed = low[:-1] + ((low[-1][-1],),)
        q = next(
            (
                q
                for q, r in _places(compressed, U, a).items()
                if q and r + (n + 1) * w == dest
            ),
            None,
        )
        _need(q is not None, "找不到末名的原位置")
    _need(low and low[-1], "未还原出原末列")
    x = len(low) - 1
    p = low[-1][-1][0]
    H = _delta(x) * d
    return low[:-1] + (
        low[-1][:-1] + ((p, H),) * n + ((p, H[:-1] + (((x, ()), (q, ())),)),),
    )


def predict(y, *, max_nodes=None):
    """先读出一笔早名，未通过完整复写时再试无早名的费用算法。"""
    y = tuple(y)
    _need(wy.standard(y), "需要标准 Y 输入")
    try:
        t = _read(y, max_nodes)
        if invert(t) == y:
            return t
    except (ValueError, IndexError, KeyError, ArithmeticError):
        pass
    return caps.predict(y, max_nodes=max_nodes)
