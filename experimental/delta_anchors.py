"""在单个双裸宿主作为满标的读法下，复核五标森林。见 delta_anchors.md。"""

from __future__ import annotations

from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.native_bt import bt_step
from . import five_labels as five, last_root, open_price
from .strong_anchors import K

TOP_KEY = (2,)
Q = ((), ((0, K(1, 1)),), ((1, K(2, 2)),))


def promote(g):
    """仅对本族的原表用。满标处把 K、裸尾合成双裸，吸收同父低段。"""
    out = []
    for x, c in enumerate(g):
        if len(c) >= 3 and not c[-1][1] and c[-2][0] == c[-1][0]:
            h = c[-2][1]
            if len(h) == 1 and len(h[0]) == 2 and h[0][0] == (x, ()):
                p = c[-1][0]
                j = len(c) - 2
                while j and c[j - 1][0] == p:
                    j -= 1
                c = c[:j] + ((p, K(x, x)),)
        out.append(c)
    return tuple(out)


def encode(g):
    return tuple(
        tuple((p, TOP_KEY if h == K(x, x) else open_price.item(h, x)) for p, h in c)
        for x, c in enumerate(g)
    )


def decode(g):
    return tuple(
        tuple((p, K(x, x) if h == TOP_KEY else open_price.forest(h, x)) for p, h in c)
        for x, c in enumerate(g)
    )


def frozen(g):
    """只固定外名 0。末标 4 的正支在这里可以先按静态词计算。"""
    e = encode(g)
    if any(h and h[0] == 1 and h != (1, (0,), ()) for c in e for p, h in c):
        raise ValueError("输入包含 0 以外的可动名字")
    return decode(st.normalize(e, verify=True))


def to_BT(w):
    return promote(five.to_BT(w))


def from_BT(b):
    if len(b) < 4 or tuple(b[:3]) != Q or any(not c for c in b[3:]):
        raise ValueError("输入没有双裸前缀或有空列")
    rows = []
    for i, c in enumerate(b[3:], 3):
        if len(c) == 1:
            color = 0
        elif len(c) == 3:
            color = 3
        elif c[-1][0] == 0:
            color = 1
        elif c[-1][1] == K(i, i) or i + 1 == len(b) and c[-1][1]:
            color = 4
        else:
            color = 2
        rows.append((color, c[0][0]))
    w = five.word(five.tree(rows))
    if to_BT(w) != tuple(b):
        raise ValueError("不在该候选公式的像内")
    return w


def project(z):
    """输入限本族上项或直接正支。新高源已经移位时不冻结。"""
    raw = promote(five.read_branch(z))
    if any(h and h[0] == 1 and h != (1, (0,), ()) for c in encode(raw) for p, h in c):
        return raw
    return frozen(raw)


def compressed(t, n):
    """直接缩去头 n−1 份。"""
    r = promote(five.blocks(t, n))
    x = len(five.plan(t)) + 2
    offset = (n - 1) * (x - 1)

    def shift(c):
        return tuple(
            (p - offset if p else 0,
             tuple(tuple((a - offset if a else 0, h0) for a, h0 in col) for col in h))
            for p, h in c
        )

    return r[:x] + tuple(shift(c) for c in r[x + offset:])


def check(t, branches):
    w = five.word(t)
    b = to_BT(w)
    assert bt_standard(b) and from_BT(b) == w and b <= last_root.cap(w)
    assert frozen(b) == b
    c = five.plan(t)[-1][0]
    for n in range(1, branches + 1):
        s = wy.step(w, n)
        v = project(s)
        assert bt_standard(v)
        if c == 4:
            assert v == compressed(t, n)
            lo, hi = bt_step(b, n), bt_step(b, n + 1)
            assert lo < v < hi
            cut = lo[:-1] + (lo[-1] + ((1, ()),),)
            assert bt_step(cut, 1)[:len(v) - 1] == v[:-1]
        else:
            lo, hi = bt_step(b, n - 1), bt_step(b, n)
            assert lo < v <= hi and v[:-1] == hi[:-1]
            if c == 0:
                assert to_BT(s) == v
    return w, b


def main(depth=5, branches=2):
    entries = []
    for m in range(1, depth + 1):
        for t in five.forests(m):
            if all(c == 4 for c, u in t):
                entries.append(check(t, branches))
    entries.sort()
    assert all(x < y and a < b for (x, a), (y, b) in zip(entries, entries[1:]))
    print("核对", len(entries), "个上项、全体严格次序以及", len(entries) * branches, "个正支。")


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
