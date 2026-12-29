"""多档双宿主费用以后的一笔闭附高。见 j_grade_closed.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from . import column_words as columns
from . import j_grade_names as names
from . import j_grade_words as plain
from . import shift_y
from .chain_probe import _delta
from .j_prices import _auxiliary, _body, _decode, _inside
from .j_trees import price
from .reverse_open import _need


def _standard_body(t):
    try:
        return columns.invert(t)
    except ValueError:
        return names.invert(t)


def _recover_body(z, limit):
    try:
        return columns.predict(z, max_nodes=limit)
    except ValueError:
        return names.predict(z, max_nodes=limit)


def _seat(b, n, prev, d):
    W, _ = names._open(b, n, 0, prev, d)
    _auxiliary(W)
    z = _decode(W)
    return z[:-1], z[-1]


def _height(x, d, t):
    return _delta(x) * (d - 1) + tuple(c or ((x, ()),) for c in _copy(t, 0, x + d))


def pair(b, n, t, *, previous=(), grade=None, word=None):
    """给定上盖、付款数、内部森林，可另外给出内部 Y 代表。"""
    _need(bt_standard(t) and t, "内部须是标准非空 BT 森林")
    _need(bt_standard(b), "上盖须是真正标准的树")
    peak = names._grade(b)
    d = peak if grade is None else grade
    prev = tuple(previous)
    _need(
        type(d) is int and 1 <= d <= peak and type(n) is int and n >= 0,
        "次数或笔数错误",
    )
    _need(
        all(type(i) is int and i > d for i in prev)
        and (prev or (d,))[0] == peak
        and all(i >= j for i, j in zip(prev, prev[1:])),
        "较高档次未按弱降排列",
    )
    x = len(b) - 1
    p = b[-1][0][0]
    c = tuple((p, _delta(x) * i) for i in prev + (d,) * n) + ((p, _height(x, d, t)),)
    goal = b[:-1] + (c,)
    _need(bt_standard(goal), "此处不允许所给的内部高度")
    if word is None:
        word = _standard_body(t)
    inner = _body(t, word)
    prefix, base = _seat(b, n, prev, d)
    raw = shift_y.shift(prefix, base, inner)
    return goal, normalize(raw)


def _match(c, x):
    if not c or not c[-1][1]:
        return False
    h = c[-1][1]
    k = 0
    while h[k : k + 1] == _delta(x):
        k += 1
    return k + 1 < len(h) and h[k] == ((x, ()),)


def invert(t, *, body=_standard_body):
    """反编译多档末闭高，也接受此前的高次早名和无名费用词。"""
    _need(bt_standard(t), "须给标准 BT 父式")
    x = len(t) - 1
    if x < 1 or not _match(t[x], x):
        return names.invert(t)
    p, h = t[x][-1]
    d = 1
    while h[d - 1 : d] == _delta(x):
        d += 1
    inner = _inside(_copy(h[d - 1 :], x + d, 1 - d), x)
    prior = tuple(len(a) for _, a in t[x][:-1])
    n = prior.count(d)
    peak = prior[0] if prior else d
    upper = t[:x] + (((p, price(peak + 1, x)),),)
    z, y = pair(
        upper, n, inner, previous=prior[: len(prior) - n], grade=d, word=body(inner)
    )
    _need(z == t, "所给费用串不属于这一形式")
    return y


def _locate(y):
    i = next((j for j in range(2, len(y)) if y[j] == 2), None)
    _need(i is not None, "缺少虚根 2")
    v = (1,) + y[i:]
    R = wy.rows(v, check=False)
    for j in range(2, len(v) - 1):
        h, p = R[j][-1]
        d = wy.degree(h)
        if (
            d > 0
            and h == wy.extend((), p, d)
            and all(a == p for g, a in R[j])
            and v[j + 1] == 2 * v[j] - v[p]
        ):
            return v[: j + 1], d, tuple(1 + u - v[j + 1] for u in v[j + 1 :])
    raise ValueError("没有和主列等高的副列")


def predict(y, *, max_nodes=None, body=None):
    """从一条标准 Y 词反读闭附高。body 如给出，应从标准 Y 读内部 BT。"""
    y = tuple(y)
    _need(wy.standard(y), "须给标准 Y 词")
    try:
        header, d, z = _locate(y)
        _need(z and min(z) >= 1 and shift_y.simple_roots(z), "内部不是可直接装入的词")
        low = plain.predict(normalize(header), max_nodes=max_nodes)
        x = len(low) - 1
        p, h = low[-1][-1]
        _need(h == price(d, x), "临时末笔次数有误")
        if all(t == 1 for t in z):
            inner = ((),) * (len(z) + 1)
        else:
            u = normalize(z)
            inner = _recover_body(u, max_nodes) if body is None else body(u)
        result = low[:-1] + (low[-1][:-1] + ((p, _height(x, d, inner)),),)
        if (
            bt_standard(result)
            and invert(
                result, body=lambda _: normalize(z) if any(inner) else (1,) * len(inner)
            )
            == y
        ):
            return result
    except (ValueError, IndexError, KeyError, ArithmeticError):
        pass
    return names.predict(y, max_nodes=max_nodes)
