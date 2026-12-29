"""第一行及活动的复合行收末根，实有后体的上父用单个双裸宿主。"""

from __future__ import annotations

from collections import Counter

from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low.native_bt import bt_step, show_bt
from . import five_labels as five, last_root
from .anchor_chain import analyze, _shift
from .strong_anchors import K, I

Q = ((), ((0, K(1, 1)),), ((1, K(2, 1)), (1, ())))


def _table(a):
    out = [(), ((0, K(1, 1)),)]
    old = 0
    for j, b in enumerate(a.blocks):
        q = b.q
        if not b.t:
            break
        out.append(((q, K(q + 1, q)), (q, ())))
        for pos, (c, p) in enumerate(b.rows):
            x = len(out)
            p += q - 1
            final = pos + 1 == len(b.rows)
            end = final and j + 1 == len(a.blocks)
            if c == 0 and end:
                out.append(((p, ()),))
                continue
            col = ((p, K(x, 0)),)
            if c >= 2:
                local = old if final and c == 2 else q
                if local:
                    col += ((q, K(x, local)),)
            if final and not end:
                if c == 4:
                    old = q
                col += ((0, K(x, x) if a.blocks[j + 1].t else I(x)),)
            elif end and a.width:
                col += ((0, ()),) * a.width
            elif c in (1, 3):
                col += ((0, ()),)
            elif c == 4 or end and c == 2:
                col += ((q, ()),)
            out.append(col)
    return tuple(out)


def to_BT(w, *, verify=True):
    b = _table(analyze(w))
    if verify and not bt_standard(b):
        raise ValueError("未通过原生 BT 标准性核对")
    return b


def from_BT(b, *, verify=True):
    b = tuple(b)
    if b[:3] != Q:
        raise ValueError("不是本族起点")
    rows = [((), 0), ((0,), 1), ((1, 1), 2)]
    q = 1
    old = ()
    x = 3
    while x < len(b):
        c = b[x]
        if not c:
            raise ValueError("本族不含额外空列")
        final = x + 1 == len(b)
        p = c[0][0]
        high = 0
        extra = 0
        advance = False
        cold = 0
        if len(c) >= 2 and c[-1][0] == 0 and c[-1][1]:
            advance = True
            high = 1
            extra = int(len(c) == 3 and c[1] == (q, K(x, q)))
            keys = old + ((q,) if extra else ())
        elif x == q + 2 and c[1:2] == ((q, K(x, q)),) and c[2:3] == ((0, ()),):
            high = 1
            keys = old + (q,)
            cold = len(c) - 2
        elif len(c) == 1:
            keys = ()
        elif c[-1] == (0, ()):
            keys = old + (q,) if len(c) == 3 else ()
            high = 1
        elif c[-1] == (q, ()):
            keys = old + (q,)
            high = 2 if c[1] == (q, K(x, q)) else 0
        else:
            keys = old + (q,)
        rows.append(((p,) + (q,) * len(keys), high))
        if advance:
            old = keys
            q = x
            rows.append(((q,) * (len(old) + 2), 2))
            if c[-1][1] == I(x):
                if not final:
                    raise ValueError("冷上父后不应再有可见点")
                break
            x += 1
            if x >= len(b) or b[x] != ((q, K(x, q)), (q, ())):
                raise ValueError("缺少活动首点")
        elif cold:
            if not final:
                raise ValueError("宽度尾只能位于最右")
            for i in range(1, cold):
                rows.append(((x + i - 1,) * (len(keys) + i + 1), 1))
        x += 1
    w = plain_y.decode(tuple(rows))
    if to_BT(w, verify=verify) != b:
        raise ValueError("父槽与本族收费不一致")
    return w


def _fresh(w, rows, x, verify):
    seed = w[:x] + (w[x] + 1,)
    a = analyze(seed)
    if a.last not in (1, 3, -2) or len(w) % x or len(w) < 2 * x:
        raise ValueError("新源以前的接缝不合规")
    b = _table(a)
    physical = wy.rows(seed)
    n = len(w) // x - 1
    visible = len(b) - 1
    out = [()]
    for i in range(n + 1):
        off, d = x * i, visible * i
        earlier = tuple(wy.moved(h, 0, k * x) for k in range(i) for h, p in physical[-1][:-1])
        for j in range(1, x + int(i < n)):
            old = physical[j] if j < x else physical[j][:-1]
            p = old[0][1] + off
            expected = tuple((h, p) for h in earlier) + tuple(
                (wy.moved(h, 0, off), v + off) for h, v in old
            )
            if rows[off + j] != expected:
                raise ValueError("新源的实际复制行不符")
        if i < n or a.width > 1:
            out.extend(_shift(c, d) for c in b[1:-1])
            out.append(_shift(b[-1][:-1], d))
            continue
        if a.width == 1:
            if len(a.blocks) == 1:
                out.append(((d, K(d + 1, d)), (d, I(d + 1))))
            else:
                out.extend(_shift(c, d) for c in b[1:-3])
                y = d + len(b) - 3
                out.append(_shift(b[-3][:-1], d) + ((d, I(y)),))
            continue
        out.extend(_shift(c, d) for c in b[1:-2])
        if a.blocks[-1].rows[-2][0] == 0:
            parent = b[-2][0][0] + d
            owner = d + x - 1
            last_name = d - x + (a.blocks[-1].q if a.last == 3 else 0)
            out.append(((parent, K(owner, last_name)), (parent, ())))
        else:
            out.append(_shift(to_BT(seed[:-1], verify=False)[-1], d))
    result = tuple(out)
    if verify and not bt_standard(result):
        raise ValueError("新源的候选未通过 BT 标准性核对")
    return result


def project(w, *, verify=True):
    """含第一次出现非零首根的正支。"""
    w = tuple(w)
    rows = wy.rows(w)
    fresh = {h[0][1] for row in rows for h, p in row if h[0][1]}
    return _fresh(w, rows, min(fresh), verify) if fresh else to_BT(w, verify=verify)


def check_branch(w, n, verify=True):
    if n < 1:
        raise ValueError("需要正支")
    a = analyze(w)
    b = _table(a)
    z = wy.step(a.word, n)
    v = project(z, verify=verify)
    if a.last == -1:
        assert v == bt_step(b, n + 1)
    elif a.width > 1:
        lo, hi = bt_step(b, n), bt_step(b, n + 1)
        assert lo < v < hi and v == hi[:len(v)]
    else:
        lo, hi = bt_step(b, n - 1), bt_step(b, n)
        assert lo < v <= hi and hi[:len(v)-1] == v[:-1]
    return z


def main(size=4, generations=3, branches=2):
    seen = {}
    counts = Counter()

    def walk(w, d):
        if w in seen:
            return
        b = to_BT(w)
        seen[w] = b
        a = analyze(w)
        assert from_BT(b) == w and b <= last_root.cap(w)
        for n in range(1, branches + 1):
            z = check_branch(w, n)
            counts[a.last] += 1
            if d < generations and a.last in (-1, 0, 2, 4):
                walk(z, d + 1)

    for i in range(1, size + 1):
        for t in five.forests(i):
            if all(c == 4 for c, u in t):
                walk(five.word(t), 1)
    entries = sorted(seen.items())
    assert all(x < y and a < b for (x, a), (y, b) in zip(entries, entries[1:]))
    print("已核对", len(seen), "个上项、全体次序、双向回读和", sum(counts.values()), "条正支。")
    print("按末标统计，−1 为空末块，−2 为冷尾", dict(sorted(counts.items())))


if __name__ == "__main__":
    import sys
    main(*(int(x) for x in sys.argv[1:]))
