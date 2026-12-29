"""在多父上盖的一次早名 K_q 之下再写一个孩子。见 j_named_child.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from .chain_probe import _delta, _direct
from .j_exterior import _copy_once, _mixed
from .j_grade_caps import _cap
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _price(x, k):
    _need(k in (0, 1, 2, -1), "只识别裸、J₁、J₂、L₁")
    if not k:
        return ()
    return _delta(x) if k < 0 else price(k, x)


def _role(W, x, r):
    """r 到 x 的底行路上，第一枝的末次数。较早的兄弟不计。"""
    while x > r and W[x][0][1] > r:
        x = W[x][0][1]
    return wy.degree(W[x][-1][0]) if x > r and W[x][0][1] == r else 0


def _earliest(W, x, a, k, *, skip=False):
    row = W[x][:-1] if skip else W[x]
    for h, _ in row:
        r = wy.root(h)
        if len(h) != 2 or r < a:
            continue
        if k < 0 and wy.degree(h) == -k:
            return r
        if k > 0 and not wy.degree(h) and _role(W, x, r) >= k:
            return r
    return x


def _seat(b, levels, q, k):
    W, dest = names._open(b, levels, q)
    p = b[-1][-1][0]
    g = W[-1][-1][0]
    t = wy.root(g)
    _need(wy.degree(g) == 1 and len(g) == 2, "需要一次高标")
    if dest > t and W[-2] and W[-2][-1][0] == wy.extend(g, dest, 0):
        W.pop()
        return W, len(W) - 1, wy.root(W[-1][1][0])

    if q == p and dest < t:
        dest = t
    _mixed(W, dest)
    a = wy.root(W[-1][1][0])
    try:
        u, delta = _copy_once(W.copy(), a)
        W = list(wy.rows(u, check=False))
        a += delta
    except ValueError:
        # 旧 λ 没有可用的整份复制时，实际起点是下一枚低标。
        a = next((wy.root(h) for h, _ in W[-3] if len(h) == 2 and wy.root(h) > a), None)
        _need(a is not None, "没有更晚的可用低标")
    f = len(W) - 3
    if q > p and (k in (0, 1) or _earliest(W, f - 1, a, k, skip=k < 0) != f - 1):
        return W, f - 1, a
    if not k:
        return W, f, a
    W.append(W[f + 1][:-1])
    return W, len(W) - 1, a


def _encode(b, levels, q, k):
    W, x, a = _seat(b, levels, q, k)
    if not k:
        _direct(W, x, wy.extend((), 0, 0))
    elif k == 1:
        _direct(W, x, wy.extend((), a, 0))
        _direct(W, a, wy.extend((), a, 1))
    else:
        r = _earliest(W, x, a, k)
        if k == -1 and r != x and _role(W, x, r) >= 2:
            return _cap(_encode(b, levels, q, 2), False, 1)
        if k > 0 and r != x:
            _direct(W, x, wy.extend((), r, 0))
            _direct(W, r, wy.extend((), r, k))
        else:
            _direct(W, x, wy.extend((), r, abs(k)))
        if k < 0:
            j = len(W) - 1
            _direct(W, j, wy.extend((), r, -k))
            _mixed(W, j)
    return normalize(_decode(W))


def pair(b, n, q, k):
    """从多父 J₂ 上盖末笔降出 n 笔 L₁、K_q，再给本列写一个孩子。k=-1 表示 L₁。"""
    _need(
        type(n) is int and n >= 0 and type(q) is int and q > 0, "需要非负计数及正旧名"
    )
    _need(type(k) is int, "需要整数次数")
    levels = (1,) * (n + 1)
    t, _ = names.pair(b, levels, q)
    y = t + (((len(t) - 1, _price(len(t), k)),),)
    _need(bt_standard(y), "孩子未通过原生 BT 标准性")
    u = _encode(b, levels, q, k)
    _need(wy.standard(u), "没有生成原生标准词")
    return y, u


def invert(t):
    t = tuple(t)
    m = len(t) - 1
    _need(
        m > 1 and len(t[m]) == 1 and t[m][0][0] == m - 1 and bt_standard(t),
        "末列须只有一笔且首父是前一列",
    )
    k = next((j for j in (0, 1, -1, 2) if _price(m, j) == t[m][0][1]), None)
    _need(k is not None and t[m - 1], "末列或前列形状错误")
    h = t[m - 1][-1][1]
    _need(len(h) == 1 and len(h[0]) == 2, "前列末笔不含一次早名")
    q = h[0][1][0]
    b, levels = names._upper(t[:-1], 1)
    _need(
        q > 0 and levels[0] == 1 and names._make(b, levels, q) == t[:-1],
        "前列末段须是同父的 L₁ 串和一个正早名",
    )
    return pair(b, len(levels) - 1, q, k)[1]


def _heads(v):
    rows = wy.rows(v, check=False)
    for i in range(2, len(v) - 1):
        if not rows[i]:
            continue
        h, _ = rows[i][-1]
        if len(h) == 3 and h[0][2] == 1 and h[1][2] == 0:
            W = list(rows[: i + 1])
            dest = wy.root(h)
            g = h[:-2] + (wy.END,)
            try:
                _direct(W, dest, g)
                raw = _mixed(W, dest)
                yield raw, len(raw) - 3, dest
            except (ValueError, ArithmeticError, IndexError):
                continue
        if len(h) == 2 and wy.degree(h) == 1 and i + 3 < len(v):
            if not rows[i + 1] or len(rows[i + 2]) != 2:
                continue
            if (
                rows[i + 1][0][1] != i
                or rows[i + 1][1:] != rows[i][1:]
                or rows[i + 2][0][1] != i + 1
            ):
                continue
            yield v[: i + 3], i, rows[i + 2][1][1]


def predict(y):
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要有完整末段的标准 Y 词")
    last = wy.rows(y)[-1]
    _need(last, "末列不能为空根")
    k = wy.degree(last[-1][0])
    if not k and len(last) == 2:
        k = -1
    _need(k <= 2, "孩子次数过高")
    for v in names._forms(y):
        for h, i, dest in _heads(v):
            try:
                rows = wy.rows(h, check=False)
                for b, levels, coords in names._decode_heads(h, rows, i):
                    if levels[0] != 1:
                        continue
                    p = b[-1][-1][0]
                    for q, r in coords.items():
                        if q and (r == dest or q == p):
                            t = names._make(b, levels, q)
                            goal = t + (((len(t) - 1, _price(len(t), k)),),)
                            if bt_standard(goal) and invert(goal) == y:
                                return goal
            except (ValueError, ArithmeticError, IndexError, KeyError):
                continue
    raise ValueError("没有按早名后接一个孩子的公式读回")
