"""第一低行走底树，其余行只付给 0、1。五种标志和前缀收费见 five_labels.md。"""

from __future__ import annotations

from functools import lru_cache

from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.native_bt import bt_step, show_bt
from . import query_price as qp
from .ordered_arms import height
from .single_forest import hot
from .single_source import LOW, Strip
from .strong_anchors import Q, F, I, K, embedded


def plan(t):
    """列号从 3 开始，记录标志和底父。"""
    rows = []

    def emit(v, p, cap):
        for k, (color, children) in enumerate(v):
            if not 0 <= color <= cap or k and v[k - 1] < v[k]:
                raise ValueError("子标志不能增加，兄弟递归弱降")
            rows.append((color, p))
            emit(children, len(rows) + 2, color)

    emit(t, 2, 4)
    return tuple(rows)


def tree(rows):
    children = [[] for _ in range(len(rows) + 3)]
    for i, (color, p) in enumerate(rows, 3):
        if not 2 <= p < i:
            raise ValueError("底父超界")
        children[p].append((color, i))

    def collect(p):
        return tuple((color, collect(i)) for color, i in children[p])

    t = collect(2)
    if plan(t) != tuple(rows):
        raise ValueError("父串不是树的先序")
    return t


def parse_word(w):
    if tuple(w[:3]) != LOW:
        raise ValueError("开头必须是 1,3,8")
    rows = []
    stack = [2]
    for i, v in enumerate(w[3:], 3):
        while stack and w[stack[-1]] >= v:
            stack.pop()
        if not stack:
            raise ValueError("底树已离开 8")
        p = stack[-1]
        rows.append((v - 1 - w[p], p))
        stack.append(i)
    t = tree(rows)
    if not t or any(c != 4 for c, u in t):
        raise ValueError("上项须非空且每一根均为 4 点")
    return t


def word(t):
    w = list(LOW)
    for color, p in plan(t):
        w.append(w[p] + 1 + color)
    return tuple(w)


def epsilon(n):
    return ((),) + (((0, ()), (0, ())),) * (n + 1)


@lru_cache(maxsize=4096)
def code(t):
    """根不加双裸孩子，非根按标志加，再取静态标准代表。"""
    a = []

    def emit(v, p):
        for color, children in v:
            q = len(a)
            a.append(() if p is None else ((p, ()),))
            if p is not None:
                a.extend([((q, ()), (q, ()))] * color)
            emit(children, q)

    if not t or any(c != 4 for c, u in t):
        raise ValueError("只给所有根均带 4 的非空森林编码")
    emit(t, None)
    return st.normalize(tuple(a))


def witnesses(t):
    """产生使 4 点试探失败的第一父和相邻兄弟比较见证。"""
    rows = ((0, -1), (0, -1), (4, -1)) + plan(t)
    previous = {}
    last = {}
    for x in range(3, len(rows)):
        color, p = rows[x]
        previous[x] = last.get(p)
        last[p] = x
        hits = []
        if color >= 2:
            if rows[p][0] in (2, 3):
                hits.append(p)
            v = x
            while v > 2:
                u = previous[v]
                if u is not None:
                    d = v - u
                    z = x - d
                    if z < v and rows[z][0] in (2, 3):
                        for j in range(u, z + 1):
                            parent = rows[j][1]
                            if rows[j + d][1] != (parent + d if parent >= u else parent):
                                break
                            if j < z and rows[j][0] != rows[j + d][0]:
                                break
                        else:
                            hits.append(z)
                v = rows[v][1]
        yield tuple(hits)


@lru_cache(maxsize=4096)
def fees(t):
    """试探成功则给其序编码。试探失败则严格沿返回见证继承。"""
    rows = plan(t)
    result = []
    for i, ((color, p), hits) in enumerate(zip(rows, witnesses(t))):
        h = ()
        if color >= 2:
            try:
                trial = tree(rows[:i] + ((4, p),))
            except ValueError:
                if not hits:
                    raise ValueError("失败试探缺少返回见证")
                h = result[hits[0] - 3]
                assert all(result[x - 3] == h for x in hits)
            else:
                assert not hits
                h = code(trial)
                assert h < epsilon(4)
        result.append(h)
    return tuple(result)


def _upper(t):
    rows = plan(t)
    charges = fees(t)
    g = list(Q)
    for j, (color, p) in enumerate(rows):
        x = j + 3
        last = j + 1 == len(rows)
        c = ((p, K(x, 0)),)
        if color == 0:
            g.append(((p, ()),) if last else c)
        elif color == 1:
            g.append(c + ((0, ()),))
        elif color == 2:
            g.append(c + ((1, () if last else height(charges[j], x)),))
        elif color == 3:
            g.append(c + ((1, height(charges[j], x)), (0, ())))
        elif last:
            g.append(c + ((1, height(charges[j] + ((),), x)),))
        else:
            g.append(hot(p, 1, x))
    return tuple(g)


def blocks(t, n=0):
    """n=0 为上表。n≥1 为第 n 支的候选原表。"""
    rows = plan(t)
    if not rows or any(c != 4 for c, u in t) or n < 0:
        raise ValueError("上项的根均为 4 点，支号非负")
    if n == 0:
        return _upper(t)
    if rows[-1][0] != 4:
        return read_branch(wy.step(word(t), n))
    m = len(rows)
    charges = fees(t)
    M = charges[-1]
    g = list(Q)
    for i in range(n + 1):
        q = 1 + i * (m + 1)
        for j, (color, p) in enumerate(rows):
            x = len(g)
            p += i * (m + 1)
            assert x == q + j + 2
            residual = n and i == n and j == m - 2
            first = ((p, K(x, 0)),)
            if j == m - 1:
                if i == n:
                    break
                c = first + ((q, height(M, x)),) * (i + 1)
                if i + 1 == n and m == 1:
                    g.append(c + ((0, I(x)),))
                    return tuple(g)
                g.append(c + ((0, K(x, 0)), (0, ())))
                g.append(F(x + 1, x, 0))
            elif color == 0:
                g.append(((p, ()),) if residual else first)
            elif color == 1:
                g.append(first + ((0, ()),))
            elif color == 2 and residual:
                g.append(first + ((q, height(M, x)),) * i + ((q, ()),))
            elif color in (2, 3):
                tail = ((0, ()),) if color == 3 else ()
                g.append(first + ((q, height(charges[j], x)),) + tail)
            elif not residual:
                g.append(hot(p, q, x))
            else:
                tail = charges[j] + ((),)
                assert tail <= M
                g.append(first + ((q, height(M, x)),) * i + ((q, height(tail, x)),))
    return tuple(g)


def to_BT(w):
    """仅本族的候选值。"""
    return blocks(parse_word(w))


def from_BT(b):
    if len(b) < 4 or tuple(b[:3]) != Q or any(not c for c in b[3:]):
        raise ValueError("开头或列形不符")
    rows = []
    for i, c in enumerate(b[3:], 3):
        if len(c) == 1:
            color = 0
        elif len(c) == 2:
            if c[1][0] == 0:
                color = 1
            elif i == len(b) - 1 and c[1][1]:
                color = 4
            else:
                color = 2
        else:
            color = 3 if c[-1][0] == 0 else 4
        rows.append((color, c[0][0]))
    t = tree(rows)
    if blocks(t) != tuple(b):
        raise ValueError("读回的父号或价格不符")
    return word(t)


def read_branch(w):
    """直接从原生 Y 行读本族的上项或正支，不输入上项及 n。范围外不保证。"""
    rows = wy.rows(w)
    fresh = {h[0][1] for c in rows for h, p in c if h[0][1]}
    if fresh:
        return _fresh(w, rows, min(fresh))
    y = Strip(w)
    anchors = sorted(y.users)
    if not anchors or anchors[0] != 1:
        raise ValueError("缺少上父 1")
    by_anchor = {}
    for q, end in zip(anchors, anchors[1:] + [y.n - 1]):
        rows = []
        for x in range(q + 2, end + 1):
            if y.upper[x] == q:
                color = 4
            else:
                color = 2 * int(y.keys[x][-1] == q) + int(y.upper[x] == 0)
            rows.append((color, y.parents[x][0] - q + 1))
        by_anchor[q] = fees(tree(rows))

    def charge(x, q):
        z = y._direct(x, q)
        return by_anchor[q][z - q - 2]

    g = [()]
    for x in range(1, y.n):
        if x in y.hidden:
            continue
        c = []

        def put(p, h):
            while c and c[-1][0] == p and c[-1][1] < h:
                c.pop()
            c.append((p, h))

        put(y.parents[x][0], K(x, 0) if y._active(x) else ())
        for i, q in enumerate(y.keys[x][1:], 1):
            if y.upper[x] == q:
                continue
            if y.upper[x] < 0 and x + 1 == y.n and i + 1 == len(y.keys[x]):
                put(y.parents[x][i], ())
            else:
                put(y.parents[x][i], height(charge(x, q), x))
        q = y.upper[x]
        if q >= 0:
            if q == 0 and x not in y.users:
                put(q, ())
            elif y.warm[x if q else x + 1]:
                put(q, K(x, 0))
                put(q, ())
            elif q == 0:
                put(q, I(x))
            else:
                put(q, height(charge(x, q) + ((),), x))
        g.append(tuple(c))
    return tuple(g)


def _fresh(w, rows, x):
    """把第一枚新源以前的接缝升一，还原本地形状，逐行核对复制。"""
    t = parse_word(tuple(w[:x]) + (w[x] + 1,))
    local = plan(t)
    top = local[-1][0]
    charges = fees(t)
    n = len(w) // x - 1
    if top not in (1, 3) or n < 1 or (n + 1) * x != len(w):
        raise ValueError("新高源不属于本族的支")

    def lam(a):
        return wy.extend((), a, 0)

    def mu(a):
        return wy.extend((), a, 1)

    def eta(a):
        return wy.extend(mu(a), a + 1, 0)

    g = [()]
    for i in range(n + 1):
        r, q = i * x, i * x + 1
        bundle = tuple(
            h for a in range(0, r, x)
            for h in ((lam(a), eta(a)) if top == 3 else (lam(a),))
        )
        for j in range(1, x + int(i < n)):
            u = r + j
            last = u + 1 == len(w)
            if j == 1:
                p, color = r, 1
                actual = ((lam(r), r), (mu(r), r))
            elif j == 2:
                p, color = q, 4
                actual = ((lam(r), q), (eta(r), q), (mu(r), q))
            else:
                color, p = local[j - 3]
                p += r
                h = charges[j - 3]
                if j == x:
                    color -= 1
                actual = ((lam(r), p),)
                if color >= 2:
                    actual += ((eta(r), q),)
                if color in (1, 3, 4):
                    actual += ((mu(r), q if color == 4 else r),)
            if rows[u] != tuple((b, p) for b in bundle) + actual:
                raise ValueError("新高源复制的实际行不符")
            first = ((p, K(u, r)),)
            if j <= 2:
                c = F(u, p, r)
            elif color == 0 and last:
                c = ((p, K(u, r - x)),)
                if top == 3:
                    c += ((p, height(charges[-1], u)),)
                c += ((p, ()),)
            elif color == 0:
                c = first
            elif color == 1:
                c = first + ((r, ()),)
            elif color == 2 and last:
                c = first + ((q, ()),)
            elif color in (2, 3):
                c = first + ((q, height(h, u)),) + (((r, ()),) if color == 3 else ())
            elif last:
                c = first + ((q, height(h + ((),), u)),)
            else:
                c = first + ((q, K(u, r)), (q, ()))
            g.append(c)
    return tuple(g)


def check(t, branches=2):
    z, b = word(t), blocks(t)
    assert wy.standard(z) and parse_word(z) == t
    assert bt_standard(b) and from_BT(b) == z and to_BT(z) == b
    assert read_branch(z) == b
    rows = plan(t)
    color = rows[-1][0]
    if color != 4:
        for n in range(1, branches + 1):
            w = wy.step(z, n)
            v = read_branch(w)
            lo, hi = bt_step(b, n - 1), bt_step(b, n)
            assert wy.standard(w) and lo < v <= hi and v[:-1] == hi[:-1] and bt_standard(v)
            if color == 0:
                assert to_BT(w) == v
        return z, b
    d = len(rows) + 1
    for n in range(1, branches + 1):
        r = blocks(t, n)
        w = wy.step(z, n)
        y = Strip(w)
        assert read_branch(w) == r
        assert y.n == 1 + (n + 1) * d and wy.standard(w)
        for i in range(n + 1):
            q = 1 + i * d
            seq = (0,) + tuple(1 + k * d for k in range(i + 1))
            assert y.parents[q + 1] == (q,) * (i + 2)
            assert y.keys[q + 1] == seq and y.upper[q + 1] == q
            for j, (color, p) in enumerate(rows, 3):
                x = j + i * d
                if x == y.n:
                    break
                assert y.keys[x] == ((0,) if color < 2 else seq)
                assert y.parents[x] == (p + i * d,) + (q,) * ((i + 1) if color >= 2 else 0)
                assert y.upper[x] == (0 if j == len(b) - 1 else (-1, 0, -1, 0, q)[color])
        lo, hi = bt_step(b, n), bt_step(b, n + 1)
        raised = lo[:-1] + (lo[-1] + ((0, ()),),)
        assert bt_standard(raised)
        off = (n - 1) * d
        embedded(raised, r, [0] + list(range(1 + off, len(lo) + off)))
        cut = lo[:-1] + (lo[-1] + ((1, ()),),)
        embedded(r, bt_step(cut, n), tuple(range(len(r))))
        v = qp.normalize(r, verify=True)
        assert lo < v < hi and bt_standard(v)
    return z, b


@lru_cache(maxsize=None)
def forests(n, cap=4):
    if not n:
        return ((),)
    return tuple(
        ((color, sub),) + tail
        for color in range(cap + 1)
        for i in range(n)
        for sub in forests(i, color)
        for tail in forests(n - i - 1, color)
        if not tail or (color, sub) >= tail[0]
    )


def main(depth=5, branches=3):
    entries = []
    for m in range(1, depth + 1):
        for t in forests(m):
            if all(c == 4 for c, u in t):
                entries.append(check(t, branches))
    entries.sort()
    assert all(x < y and a < b for (x, a), (y, b) in zip(entries, entries[1:]))
    print("已核对", len(entries), "个词、全体的严格次序及", len(entries) * branches, "个正支。")


if __name__ == "__main__":
    import sys
    from low import parse_y

    if sys.argv[1:2] == ["--example"]:
        w = parse_y(sys.argv[2])
        print(show_bt(to_BT(w)))
        check(parse_word(w), 3)
    else:
        main(*(int(x) for x in sys.argv[1:]))
