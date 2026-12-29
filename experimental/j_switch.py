"""在第一付款组以 K_s 结束时，直接进入更早付款父。见 j_switch.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from .chain_probe import _delta, _direct
from .j_exterior import _copy_once, _early, _mixed, _path
from .j_forest import _block, _charge, _code, _levels
from .j_prices import _auxiliary, _body, _decode, _inside, _rows
from .j_public import inverse as regular
from .reverse_all import successor
from .reverse_open import _need
from .shift_y import concatenate


def _name(h, x):
    if (
        len(h) == 1
        and len(h[0]) == 2
        and h[0][0] == (x, ())
        and h[0][1][0] < x
        and not h[0][1][1]
    ):
        return h[0][1][0]
    return None


def _segment(levels, p, s, n):
    if s == p:
        W, v, _ = _rows(levels, p, n, p)
        _mixed(W, v)
        image, delta = _copy_once(W, 3)
        return list(wy.rows(image + (image[-2],), check=False)), delta
    W, _, _ = _rows(levels, p, n, None)
    W.pop()
    return W, 0


def _until(W, u, h):
    b = W[-1][-1][0]
    while b < h:
        b = successor(W[u], u, b)
        _need(b <= h, "不能在较早付款列读到目标位置")
        W[-1] += ((b, u),)


def inverse(t):
    """带一枚 K_s 的第一组，及一组更早的付款。其余形状交回前一算法。"""
    _need(bt_standard(t), "需要上界以内的标准 BT 项")
    if not t or not t[-1]:
        return regular(t)
    c = t[-1]
    x = len(t) - 1
    p = c[0][0]
    q = c[-1][0]
    m = next((i for i, (a, _) in enumerate(c) if a != p), len(c))
    s = _name(c[m - 1][1], x)
    if m == len(c) or s is None:
        return regular(t)
    b = t[:-1] + (_charge(x, p),)
    _need(bt_standard(b), "本位没有纯树上盖")
    d = _levels(b)
    path = _path(b)
    _need(
        s in path and q in path and q < p and all(a == q for a, _ in c[m:]),
        "要求两组首父链上的费用",
    )
    n = m - 1
    _need(all(h == _delta(x) for a, h in c[:n]), "第一组应在若干笔 Δ 后付一枚旧名")
    y = _code(d)
    _need(y[-2] == _block(d[-1])[1], "同父叶有未处理的余量")
    W, D = _segment(d, p, s, n)
    stride = len(y) - 4
    a = 3 + n * stride + D
    g = wy.extend((), a, 1)
    v = a + stride
    coords = {u: _early(d, 3, n, u) + D if u else v for u in path}
    nxt = path[path.index(s) + 1] if s < p else None
    limit = g if nxt is None else wy.extend(g, coords[nxt], 0)
    W[-1] = tuple((h, k) for h, k in W[-1] if h < limit)
    _need(W[-1], "没有保留第一父的行")
    tail = c[m:]
    single = tail[0][1] if len(tail) == 1 else None
    if single == ():
        u = coords[q] if q else a
        W[-1] += ((successor(W[u], u, W[-1][-1][0]), u),)
        return normalize(_decode(W))
    if tail == _charge(x, q):
        _until(W, coords[q], wy.extend((), v, int(s == p)))
        _direct(W, v, wy.extend((), v, 2))
        return normalize(_decode(W))
    k = _name(single, x) if single is not None else None
    _need(k is None or k in path, "外名不在首父链上")
    low = max(nxt, k) if k is not None and nxt is not None else nxt
    h = (
        g
        if single == _delta(x) or low is None or low > q
        else wy.extend(g, coords[low], 0)
    )
    _until(W, coords[q], h)
    dest = len(W) - 1 if h == g else coords[low]
    _direct(W, dest, g)
    if k is not None or single == _delta(x):
        receiver = dest if k is None else coords[k] if k else 3
        return normalize(_mixed(W, receiver))
    _auxiliary(W)
    template = _decode(W)
    slots = tuple(_inside(e, x) for _, e in tail)
    _need(all(t0 and bt_standard(t0) for t0 in slots), "末组应由正闭附高组成")
    return normalize(
        concatenate(
            template[:-1], template[-1], (_body(t0, inverse(t0)) for t0 in slots)
        )
    )
