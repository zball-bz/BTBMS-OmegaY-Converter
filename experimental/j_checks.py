"""复核纯 ΔI 树的两边标准性、末裸分支及末笔降高的原生读写。"""

from collections import Counter

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step

from . import j_forest as j
from .j_prices import last_prices


def _generate(limit, prefix=()):
    yield prefix
    if len(prefix) < limit:
        d = prefix[-1] if prefix else 0
        for t in range(1, d + 2):
            if t > d and prefix[-2:] == (d, d):
                continue
            yield from _generate(limit, prefix + (t,))


def _ordered(levels):
    """按原树的子词边界判同胞不增。"""

    def visit(i, d):
        last = None
        while i < len(levels) and levels[i] > d:
            start = i
            i = visit(i + 1, d + 1)
            if i < 0 or last is not None and levels[start:i] > last:
                return -1
            last = levels[start:i]
        return i

    return visit(0, 0) >= 0


def _last_bare(b, d, y, count):
    for p in range(len(b)):
        z = b + (((p, ()),),)
        if not bt_standard(z):
            continue
        v = j.last_bare(z)
        for n in range(3):
            w = wy.step(v, n)
            if p == 0:
                assert w == y * (n + 1)
            elif p < len(d) or d[-1] == 1 and max(d) > 1:
                assert w + (6,) == j.reverse(bt_step(z, n))
            elif d[-1] == 1:
                assert w == j.reverse(bt_step(z, n))
            else:
                m = (n + 1) * j._block(d[-1])[0] - 1
                # 对过长的同父段直接算码，避免逐个展开空间巨大的 BT 分支。
                assert w + (6,) == j._code(d + (d[-1],) * m)
            count["bare_steps"] += 1


def _last_prices(b, count):
    p = b[-1][0][0]
    names = [None, 0]
    while p:
        names.append(p)
        p = b[p][0][0]
    for q in names:
        for n in (0, 1):
            t, y = last_prices(b, n, q)
            assert bt_standard(t) and wy.standard(y)
            if q is None:
                assert t == bt_step(b, n)
            count["last_prices"] += 1


def audit(limit=11, extension_limit=8):
    counts = Counter()
    prev = ()
    for d in _generate(limit):
        b = j._tree(d)
        y = j._code(d)
        ok = _ordered(d)
        assert ok == bt_standard(b) == wy.standard(y), (d, y)
        counts["good" if ok else "bad"] += 1
        if not ok:
            continue
        assert y > prev and j.forward(y) == b and j.reverse(b) == y
        prev = y
        if not d or len(d) > extension_limit:
            continue
        _last_bare(b, d, y, counts)
        _last_prices(b, counts)
    return dict(counts)


if __name__ == "__main__":
    print(audit())
