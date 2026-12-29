"""纯 ΔI 森林末列降高。包括全部早名、根层以及可递归的闭附高，见 j_forest.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _copy

from .chain_probe import _close, _delta, _direct
from .j_forest import _block, _charge, _code, _levels, last_bare, reverse
from .reverse_all import decode, successor
from .reverse_multi import B_TOP
from .reverse_multi import compile_bt as _lower
from .reverse_open import _need
from .shift_y import concatenate, prepare


def _rows(levels, p, n, q):
    """返回付到末高以前的实列、收尾父号以及使用虚根的标志。"""
    basic = max(levels) == 1
    start = 1 if basic else 3
    y = (1, 2) + (6,) * len(levels) if basic else _code(levels)
    width = len(y) - 1 - start
    a = start + n * width
    g = wy.extend((), a, 1)
    if levels[-1] == 1:
        z = wy.step(y, n, check=not basic)
        W = list(wy.rows(z, check=not basic))
        _direct(W, a, g)
        dest = start
        if q is None:
            dest = len(W) - 1
            _direct(W, dest, g)
        return W, dest, basic
    r = y[-2] - _block(levels[-1])[1]
    t = n + int(q != 0)
    z = wy.step(y, t)
    W = list(wy.rows(z))
    if q == 0:
        stop = wy.extend((), a, 0)
        dest = start
    elif q is None:
        stop = g
    else:
        d = levels[q - 1]
        v = 9 if d == 1 else _block(d)[2]
        old = max(k for k in range(4, len(y) - 2) if y[k] == v)
        dest = old + t * width
        stop = g if q == p else wy.extend(g, dest, 0)
    j = next((i for i, (h, _) in enumerate(W[-1]) if h == stop), None)
    _need(j is not None, "目标行不在本份的末列上")
    row = W[-1][: j + 1]
    if r:
        W[-1] = wy.rows(z[:-1] + (z[-1] - 1,))[-1]
        W.append(row)
    else:
        W[-1] = row
    if q is None:
        dest = len(W) - 1
        _direct(W, dest, g)
    elif q == 0:
        _direct(W, a, g)
    elif q != p:
        _direct(W, dest, g)
    return W, dest, False


def _auxiliary(W):
    i = len(W) - 1
    W.append(((W[i][0][0], i),) + W[i][1:])


def _decode(W):
    raw = decode(W)
    _need(wy.rows(raw, check=False) == tuple(W), "原始行父不符")
    return raw


def _site(b, n):
    _need(type(n) is int and n >= 0, "重复数必须为非负整数")
    levels = _levels(b)
    _need(levels, "至少须有一笔 ΔI")
    x = len(b) - 1
    return levels, x, b[x][0][0]


def _price(b, p, n, h):
    return b[:-1] + (((p, _delta(len(b) - 1)),) * n + ((p, h),),)


def last_prices(b, n, q=None):
    """末点 [p^J] 改付 n 笔 Δ 后再付指定 K_q（未指定时再付 Δ）。"""
    levels, x, p = _site(b, n)
    if q is not None:
        _need(type(q) is int and 0 <= q <= p, "旧名必须是末点的严格祖先")
        a = p
        while a > q:
            a = b[a][0][0]
        _need(a == q, "旧名不在末点的首父链上")
    h = _delta(x) if q is None else (((x, ()), (q, ())),)
    goal = _price(b, p, n, h)
    W, dest, basic = _rows(levels, p, n, q)
    if not basic:
        return goal, _close(W, dest)
    _auxiliary(W)
    i = len(W) - 1
    first = successor(W[-1], i, ())
    W.append(((first, i), (successor(W[dest], dest, first), dest)))
    return goal, normalize(_decode(W))


def _body(inside, word):
    if word is None:
        word = inverse(inside)
    inner = prepare(word)
    _need(inner, "内部须有非空的 Y 代表")
    if not any(inside):
        _need(normalize(inner) == (1,) * len(inside), "空根串的代表不符")
        return (1,) * (len(inside) - 1)
    return inner


def closed_list(b, n, insides=(), bare=0, *, words=None):
    """末列同父依次付 n 笔 Δ、一串闭附高 I_x(t_i)、bare 笔裸。输入 b 给纯 J 上盖。"""
    levels, x, p = _site(b, n)
    insides = tuple(insides)
    _need(type(bare) is int and bare >= 0, "裸槽数须是非负整数")
    _need(n or insides or bare, "末列至少要有一笔")
    if words is None:
        words = (None,) * len(insides)
    words = tuple(words)
    _need(len(words) == len(insides), "内部 BT 与 Y 代表个数应一致")
    slots = [(p, _delta(x))] * n
    for t in insides:
        _need(t and bt_standard(t), "闭附高内部须是非空标准 BT 森林")
        slots.append((p, tuple(c or ((x, ()),) for c in _copy(t, 0, x + 1))))
    head = int(not slots)
    goal = b[:-1] + (tuple(slots) + ((p, ()),) * bare,)
    _need(bt_standard(goal), "所写末列超过此处的原生许可范围")
    if head and bare == 1:
        return goal, last_bare(goal)
    if not insides and not bare:
        return last_prices(b, n - 1)
    U = [_body(t, z) for t, z in zip(insides, words)]
    if bare:
        U.append(())
    W, _, _ = _rows(levels, p, n, 0)
    _auxiliary(W)
    template = _decode(W)
    raw = concatenate(template[:-1], template[-1], U)
    if bare:
        # 先为最后一个单裸高度装入空词，再按层数截它的原生支。
        k = bare - head - int(levels[-1] > 1)
        if levels[-1] > 1:
            raw = wy.step(raw, k, check=False)
        else:
            width = len(wy.step(raw, 1, check=False)) - len(raw) + 1
            raw = wy.step(raw, k, check=False)[: len(raw) + (k - 1) * width]
    return goal, normalize(raw)


def last_closed(b, n, inside, word=None):
    """末高改付 n 笔 Δ 及一笔闭附高 I_x(inside)。word 可指定内部的 Y 代表。"""
    return closed_list(b, n, (inside,), words=(word,))


def _inside(h, x):
    """逆移植。裸宿主还原为空根，内部其余父号必须严格在宿主右方。"""

    def local(t):
        return all(a > x and local(g) for c in t for a, g in c)

    z = []
    for c in h:
        if c == ((x, ()),):
            z.append(())
        else:
            _need(c and local((c,)), "有未处理的外名或宿主名")
            z.append(_copy((c,), x + 1, -x - 1)[0])
    return tuple(z)


def inverse(b):
    """纯树、末裸、末列 Δ 与早名或递归闭附高的候选逆。超出子语言时报错。"""
    _need(bt_standard(b), "原项不是上界以下的标准 BT 森林")
    if b < B_TOP:
        return normalize(_lower(b, check=False))
    roots = [i for i, c in enumerate(b) if not c]
    if len(roots) > 1:
        parts = zip(roots, roots[1:] + [len(b)])
        return normalize(
            tuple(y for i, j in parts for y in inverse(_copy(b[i:j], i, -i)))
        )
    if len(b) == 1:
        return (1,)
    x = len(b) - 1
    p, h = b[-1][-1]
    if b[-1] == _charge(x, p):
        return reverse(b)
    if b[-1] == ((p, ()),):
        return last_bare(b)
    slots = b[-1]
    _need(all(a == p for a, h in slots), "只处理同一付款父的末列")
    top = b[:-1] + (_charge(x, p),)
    _need(bt_standard(top), "本位没有可用的 ΔI 上盖")
    n = 0
    while n < len(slots) and slots[n][1] == _delta(x):
        n += 1
    if n == len(slots):
        return last_prices(top, n - 1)[1]
    if (
        len(slots) == n + 1
        and len(h) == 1
        and len(h[0]) == 2
        and h[0][0] == (x, ())
        and not h[0][1][1]
    ):
        return last_prices(top, n, h[0][1][0])[1]
    end = len(slots)
    while end > n and not slots[end - 1][1]:
        end -= 1
    return closed_list(
        top, n, (_inside(c, x) for _, c in slots[n:end]), len(slots) - end
    )[1]
