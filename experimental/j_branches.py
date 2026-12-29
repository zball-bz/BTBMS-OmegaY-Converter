"""从末裸串的一份或多份 BT 原生展开直接反推标准 Y 候选，见 j_branches.md。"""

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from .chain_probe import _direct
from .j_forest import _charge, _levels, reverse
from .j_prices import inverse as closed_inverse
from .reverse_all import decode
from .reverse_open import _need


def _lift(y, j, trim):
    """在第 j 支中按原末列的低根截行，再给原低根开一枚二次标。"""
    h = wy.rows(y)[-1][-1][0]
    a = wy.root(h)
    _need(h == wy.extend((), a, 0), "本式末行不是一枚根底行")
    W = list(wy.rows(wy.step(y, j)))
    if trim:
        k = next((k for k, (g, _) in enumerate(W[-1]) if g == h), None)
        _need(k is not None, "第 j 支末列没有原来的低行")
        W[-1] = W[-1][: k + 1]
    _direct(W, a, wy.extend((), a, 2))
    z = decode(W)
    _need(wy.rows(z) == tuple(W), "新接缝没有原生读回")
    return z


def branch(t, m):
    """t 在纯树后另有一列同父付款，末笔为裸。返回 t[m] 和 Y 候选，m≥1。"""
    _need(type(m) is int and m >= 1, "要求至少一份")
    _need(bt_standard(t) and len(t) > 1, "要求标准 BT 输入")
    d = _levels(t[:-1])
    x = len(t) - 1
    c = t[-1]
    _need(len(c) >= 2 and not c[-1][1], "末列应有至少两笔，最后一笔为裸")
    p = c[-1][0]
    _need(all(q == p for q, _ in c), "只处理末列同父的情形")
    b = bt_step(t, m)
    if x == 1:
        return b, closed_inverse(b)
    y = closed_inverse(t)
    double = c == ((p, ()),) * 2
    if p == 0:
        if double and m == 1:
            head = reverse(t[:-1])
            z = head + ((2,) + (6,) * len(d) if max(d) == 1 else head[3:])
        else:
            z = wy.step(y, m - 1)
    else:
        trim = x == p + 1
        j = m - int(double and d[p - 1] == 1)
        if j == 0 and not trim:
            # 原付款点不紧邻末点。第一份须补齐此前整个右端子树。
            old = y[:-1]
            root = wy.cut(y)[2]
            z = old + old[root:] + (6,)
        else:
            z = _lift(y, j, trim)
        if j:
            _need(wy.step(y, j - 1) < z < y, "不在预期的原生共尾区间")
    _need(wy.standard(z), "分支候选没有通过原生标准检验")
    return b, z


def recover(b):
    """识别 b 的一次展开来源 (t,m)，只在纯 J 前缀后的第一个异形列尝试。"""
    _need(bt_standard(b) and len(b) > 1, "要求非平凡的标准树")
    x = 1
    while x < len(b) and b[x] and b[x] == _charge(x, b[x][0][0]):
        x += 1
    _need(x < len(b) and b[x], "没有待辨识的恢复列")
    c = b[x]
    p = c[0][0]
    _need(p < x, "首父超界")
    if p:
        _need(
            len(c) > 1 and b[p] and c[-1:] == _charge(x, b[p][0][0]),
            "末槽没有恢复先前的 J",
        )
        c = c[:-1]
    _need(all(q == p for q, _ in c), "恢复列与同父查询不匹配")
    t = b[:x] + (c + ((p, ()),),)
    m, extra = divmod(len(b) - x, x - p)
    _need(
        not extra and m and bt_standard(t) and bt_step(t, m) == b,
        "不能还原为整份原生展开",
    )
    return t, m


def inverse(b):
    """输入展开后的式子，不要求调用者提供原上界或支号。"""
    return branch(*recover(b))[1]
