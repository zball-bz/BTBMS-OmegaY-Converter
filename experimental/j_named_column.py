"""在正早名 K_q 之后给一个孩子加多笔 J₁ 和裸。见 j_named_column.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize

from . import j_mixed_names as names
from . import j_named_child as child
from . import j_named_forest as forest
from . import mixed_parents as mp
from .j_prices import _decode
from .j_trees import price
from .reverse_open import _need


def _primed(W, x, a):
    r = x
    while W[r][0][1] > a:
        r = W[r][0][1]
    return (
        wy.degree(W[r][-1][0]) == 1
        and r + 1 < len(W)
        and W[r + 1][0][1] == r
        and W[r + 1][1:] == W[r][1:-1]
    )


def _encode(b, levels, q, paid, bare):
    if not paid and bare == 1:
        return child._encode(b, levels, q, 0)
    W, x, base = child._seat(b, levels, q, 1)
    a = base if paid else wy.root(W[x][1][0])
    digits = (1,) * paid + (0,) * (bare - int(not paid))
    wr = mp._Writer(False, None)
    wr.W = W
    for j, k in enumerate(digits[:-1]):
        W = wr.W
        following = digits[j + 1]
        nxt = next(
            (
                wy.root(h)
                for h, _ in W[x]
                if len(h) == 2
                and not wy.degree(h)
                and wy.root(h) > a
                and (not following or child._role(W, x, wy.root(h)))
            ),
            None,
        )
        active = _primed(W, x, a) if k else a < base or not child._role(W, x, a)
        if nxt is not None and active:
            a = nxt
            continue
        stop = len(W)
        wr.to(x, wy.extend((), a, 0))
        m = wr.renew(a, k)
        wr.W = list(forest._transport(wr.W, a, m, stop))
        x += m - a
        a = m
    wr.to(x, wy.extend((), a, 0))
    if not bare:
        wr.root(a, 1)
    return normalize(_decode(wr.W))


def _make(parent, paid, bare):
    x = len(parent) - 1
    return parent + (((x, price(1, x + 1)),) * paid + ((x, ()),) * bare,)


def pair(b, n, q, paid, bare):
    """n 为 K_q 前的 L₁ 笔数。新孩子先付 paid 笔 J₁，再付 bare 笔裸。"""
    _need(
        all(type(k) is int and k >= 0 for k in (n, paid, bare)) and paid + bare > 0,
        "各笔数须为非负整数，且孩子至少有一笔",
    )
    _need(type(q) is int and q > 0, "需要正早名")
    levels = (1,) * (n + 1)
    parent = forest._parent(tuple(b), levels, q)
    goal = _make(parent, paid, bare)
    _need(bt_standard(goal), "所给的孩子不标准")
    y = _encode(b, levels, q, paid, bare)
    _need(wy.standard(y), "未通过原生 Y 标准性")
    return goal, y


def invert(t):
    t = tuple(t)
    _need(
        len(t) > 2 and t[-1] and t[-2] and bt_standard(t), "需要有非空末列的标准 BT 表"
    )
    h = t[-2][-1][1]
    _need(len(h) == 1 and len(h[0]) == 2, "倒数第二列末笔不是一次早名")
    q = h[0][1][0]
    b, levels = names._upper(t[:-1], 1)
    paid = sum(bool(u) for _, u in t[-1])
    term, y = pair(b, len(levels) - 1, q, paid, len(t[-1]) - paid)
    _need(t == term, "末列没有按要求排列")
    return y


def _count(y, b, levels, q):
    rows = wy.rows(y, check=False)
    high = int(wy.degree(rows[-1][-1][0]) > 0)
    row = rows[-1 - high]
    _need(row, "末笔没有实收列")
    x = row[0][1]
    W, _, base = child._seat(b, levels, q, 1)
    a = base + len(normalize(_decode(W))) - len(W)
    _need(a > 0 and all(p == x for _, p in row), "末笔实父不一致或低标越界")
    marked = [
        j
        for j, (h, _) in enumerate(row[:-1])
        if len(h) == 2
        and wy.root(h) >= a
        and child._role(rows, x, wy.root(h))
        and _primed(rows, x, wy.root(h))
    ]
    paid = len(marked) + high
    bare = 0 if high else len(row) - (1 + marked[-1] if marked else 0)
    return paid, bare


def predict(y):
    """直接读实际付款行的已标记位置。只接受逐项复写相符的结果。"""
    y = tuple(y)
    _need(len(y) > 4 and wy.standard(y), "需要原生标准 Y")
    for b, levels, q in forest._possible(y):
        try:
            paid, bare = _count(y, b, levels, q)
            result, u = pair(b, len(levels) - 1, q, paid, bare)
            if u == y:
                return result
        except (ValueError, IndexError, ArithmeticError, KeyError):
            continue
    raise ValueError("未能按单个孩子的多笔费用式读回")
