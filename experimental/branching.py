"""无内层 2 的单根词和多根和。分支上的有限试算法，见 branching.md。

计算不调用字母转换器。两侧回读是字面检验，一般等秩尚未证明。
"""

from __future__ import annotations

from full import blocks
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard

from .fan import plus
from .fan_drop import bill
from .positive_triangle import (
    B,
    Triangle,
    atom_count,
    discounted,
    lift,
    maximum,
    move_row,
    project,
    record,
    settle,
)
from .three import letter


def branch(A, x):
    """把一条底祖先链限制成正三角，同时返回各位置的原号。"""
    ids = tuple(i for i, h in enumerate(A[x]) if h) + (x,)
    h = {j: i for i, j in enumerate(ids)}

    def unshift(q):
        return tuple((c, h[i], t) for c, i, t in q[:-1]) + (w.END,) if q else ()

    B = tuple(tuple(unshift(A[i][u]) for u in ids[:j]) for j, i in enumerate(ids))
    return B, ids


def normalize(f, trace=None):
    """从右向左处理每个底子树。移位相遇时须逐列核对先前同胞。"""
    groups = {}
    n = len(f)
    for x in reversed(range(n)):
        out = groups.get(x, ())
        if x == 0:
            return f[:1] + out
        c = f[x]
        i = c[0][0]
        split = False
        if out:
            same = tuple(h for h in c if h[0] == i)
            cur = gr.strength(same, x)
            rem = move_row(gr.rest(f[i], i, same, x), i, x)
            slide = move_row(same, i, x)
            delta = x - i
            earlier = gr._move(f[i + 1 : x], lambda j: j if j < i else j + delta)
            split = (
                same + rem == c
                and len(out) >= delta
                and out[: delta - 1] == earlier
                and gr.strength(slide, 2 * x - i)
                < gr.strength(tuple(t for t in out[delta - 1] if t[0] == x), x + delta)
            )
        if not split:
            seg = (c,) + out
        else:
            rest = out[delta - 1 :]
            end = next(
                (
                    k
                    for k, col in enumerate(rest)
                    if col[0][0] == x
                    and gr.strength(tuple(h for h in col if h[0] == x), x + delta + k)
                    <= cur
                ),
                len(rest),
            )
            gap = gr._move(
                rest[:end],
                lambda j: (
                    j if j < x else j - delta + 1 if j == x else j - 2 * (delta - 1)
                ),
            )
            p, hit, kind = project(gap, i, cur)
            if delta > 1:
                p = gr._move(p, lambda j: j if j <= i else j + delta - 1)
            hit = hit or end < len(rest)
            if trace is not None:
                trace.append(("project", i, end, hit, kind))
            if hit:
                r = len(p)
                seg = p + gr._move((c,) + out, lambda j: j if j <= i else j + r)
            else:
                seg = p
        old = groups.get(i, ())
        if old:
            # 同一父的后来分支本来从当前子树结束以后开始。
            j = x + 1
            while j < len(f) and f[j][0][0] >= x:
                j += 1
            old = gr._move(old, lambda k: k if k < j else k + x + len(seg) - j)
        groups[i] = seg + old


def leaf_rows(q, start=0, keep=0):
    """不能把共用的早位置合并到已写出的分支中。"""
    if q.tip and q.m > 0 and w.degree(q.peak[-2]):
        prev = Triangle(q.a[:-1])
        if prev.tip or not prev.fold or prev.s != prev.m:
            return q.expose()
        if start > prev.m:
            f = prev.plain(False)
        else:
            f = leaf_rows(prev, start, keep)
            j = len(f) - 1
            f += (discounted(prev.fees[-1], j, j + 1, w.degree(prev.rates[-1])),)
        return f + (((len(f) - 1, B),),)
    f = q.expose()
    if not q.fold or len(f) - 1 >= max(start, keep):
        return f
    x = max(start, keep)
    if x > q.m:
        return q.plain(False)
    prologue = ((),) + tuple(q.slot(j) for j in range(1, x + 1))
    row = prologue[-1] if q.ceilings[x] == q.fees[-1] else prologue[-1][:-1]
    p = q.roots[q.m]
    if q.s == q.m:
        h = w.degree(q.rates[-1])
        while row and row[-1] == (p, (h, ())):
            row = row[:-1]
        return prologue[:-1] + (row + ((p, letter(x, h + 1)),),)
    W = q.fees[-1]
    for j in reversed(range(q.s, p)):
        P = q.price(q.pred[-1] if j == q.s else q.a[-1][j])
        row, W = record(row, W, P, j, x)
    return prologue[:-1] + (row + ((q.s, B),),)


def expose(A, trace=None):
    """从左向右扫叶，给首次到达的每一位置写原列。"""
    n = len(A)
    parent = [max((j for j, u in enumerate(c) if u), default=-1) for c in A]
    children = [[] for _ in A]
    for i, p in enumerate(parent):
        if p >= 0:
            children[p].append(i)
    if any(p < 0 for p in parent[1:]):
        raise ValueError("多根")
    columns = {0: ()}
    cuts = {}
    for x in range(1, n):
        if children[x]:
            continue
        chain, ids = branch(A, x)
        q = Triangle(chain)
        other = False
        r = w.root(q.peak[-1])
        parent0 = ids[r]
        if w.degree(q.peak[-1]) == 0 and x + 1 < n:
            nextp = parent[x + 1]
            if nextp > parent0:
                other = True
            elif (
                nextp == parent0 and A[x + 1][nextp] and A[x + 1][nextp] > w.peak(A[x])
            ):
                other = True
                cuts[x] = nextp
        if other:
            c = chain + ((plus((), 0, 0),) * len(chain),)
            f = Triangle(c).expose()[:-1]
            if len(f) < len(ids):
                f = q.plain(fold=False)
        else:
            start = next((k for k, j in enumerate(ids) if j not in columns), 0)
            keep = ids.index(parent[x + 1]) if x + 1 < n and parent[x + 1] in ids else 0
            f = leaf_rows(q, start, keep)
        if trace is not None:
            trace.append((ids, "extra" if other else "std", gr.format_compact(f)))
        for h, j in enumerate(ids):
            if j in columns:
                continue
            if h >= len(f):
                continue
            columns[j] = gr._move(f[h : h + 1], lambda p: ids[p])[0]
    for x in sorted(cuts, reverse=True):
        if x + 1 not in columns or x not in columns:
            continue
        i = cuts[x]
        A0 = columns[x]
        V = columns[x + 1]
        W = tuple(t for t in V if t[0] == i)
        whole = len(W) == len(V)
        # 改用紧后支的实际发出上限，重新给前一叶的最高额计价。
        # 例如 1,4,5,3,5 在这一处只留下 K_0(0)，没有额外的裸槽。
        nxt, order = branch(A, x + 1)
        m = {u: j for j, u in enumerate(order)}
        q = Triangle(nxt + ((plus((), 0, 0),) * len(nxt),))
        H = w.peak(A[x])
        h = tuple((c, m[u], d) for c, u, d in H[:-1]) + (w.END,)
        P = q.price(h)
        test = gr._move((bill(P, len(order) - 2, len(order) - 1),), order.__getitem__)[
            0
        ]
        if W and gr.strength(test, x + 1) < gr.strength(W, x + 1):
            W = test
            whole = False
        if W and gr.strength(W, x + 1) < gr.strength(A0, x):
            f0 = tuple((k, h) for k, h in A0[:-1] if k != A0[-1][0])
            rem = move_row(gr.rest(W, x + 1, f0, x), x + 1, x)
            if rem:
                columns[x] = f0 + tuple((A0[-1][0], h) for _, h in rem)
                if whole and not children[x + 1]:
                    del columns[x + 1]
    # 仅给仍保留的位置重号。
    loc = {i: j for j, i in enumerate(sorted(columns))}
    return gr._move(tuple(columns[i] for i in sorted(columns)), loc.__getitem__)


def inside(f, trace=None):
    """优先处理左边的完整早列，免得相同的后来副本消失。"""
    n = len(f)
    for x in range(2, n - 1):
        t = f[x]
        i = t[0][0]
        if i + 1 == x:
            continue
        same = tuple(h for h in t if h[0] == i)
        rem = move_row(gr.rest(f[i], i, same, x), i, x)
        if same + rem != t:
            continue
        delta = x - i
        for j in range(1, min(delta + 1, n - x)):
            c = f[x + j]
            d = gr._move(f[i + j : i + j + 1], lambda u: u if u < i else u + delta)[0]
            if c == d:
                continue
            if c < d or c[0][0] < x or j == delta and c[0][0] == x:
                break
            # 首差在搬过来的旧段内部。遇到旧号或低价时还要保留原段。
            cur = gr.strength(same, x)
            k = next((y for y in range(x + j + 1, n) if f[y][0][0] < x), n)
            t = next(
                (
                    y
                    for y in range(x + j + 1, k)
                    if f[y][0][0] == x
                    and gr.strength(tuple(h for h in f[y] if h[0] == x), y) <= cur
                ),
                k,
            )
            gap = gr._move(f[x + j : t], lambda u: u if u < x else u - delta + 1)
            p, hit, kind = project(gap, i, cur)
            hit = hit or t < k
            if trace is not None:
                trace.append(("inside", i, x, j, len(p), hit, kind))
            if hit:
                z = x
            else:
                z = k
            return (
                f[: i + j]
                + p
                + gr._move(f[z:], lambda u: u if u < z else u + i + j + len(p) - z)
            )
    return f


def tree_settle(f, trace=None):
    """在各叶处比较包含与不含本叶的两个前缀所施加的要求。"""
    if len(f) <= 1:
        return f
    leaves = [x for x in range(2, len(f)) if x + 1 == len(f) or f[x + 1][0][0] != x]
    if leaves == [len(f) - 1]:
        return settle(f, trace)
    cut = set()
    g = lift(f, trace)
    for x in leaves:
        if f[x][0][0] == f[x][-1][0]:
            continue
        keep = f[x + 1][0][0] if x + 1 < len(f) else 0
        before = lift(f[:x])
        after = lift(f[: x + 1])
        j = next((u for u, c in enumerate(before) if after[u] != c), x)
        if j == x:
            continue
        y = x
        while y > max(keep, j) and f[y][0][0] == y - 1:
            cut.add(y)
            y -= 1
    if not cut:
        return g
    loc = {x: k for k, x in enumerate(i for i in range(len(f)) if i not in cut)}
    return gr._move(tuple(g[i] for i in loc), loc.__getitem__)


def finish(g, trace=None, *, passes=None):
    """到字面固定点为止。保护上限只用于截断尚未解决的情形。"""
    if len(g) <= 1:
        return g
    if passes is None:
        passes = max(20, 4 * len(g))
    for _ in range(passes):
        h = inside(normalize(g, trace), trace)
        if h == g:
            return h
        g = h
    raise ValueError("投影未在本次迭代界内稳定")


def form(a, trace=None, *, passes=None):
    if len(a) <= 1:
        return a
    f = expose(a, trace)
    return finish(tree_settle(f, trace), trace, passes=passes)


def predict(y, *, check=True):
    y = tuple(y)
    if 2 in y:
        raise ValueError("直接分支式只处理不含 2 的标准词")
    chunks = blocks.split_y(y, check=check)
    b = blocks.pack_bt(gr.decode(form(w.encode(c, check=False))) for c in chunks)
    if check and not bt_standard(b):
        raise ValueError("分支式未给出标准 BT 表")
    return b


def search(f, start, ranges, compute, limit):
    """给定候选下一位的若干升序闭区间，寻找实际命中的最大前缀。"""
    y = start
    while len(y) <= limit:
        g = compute(y)
        if g == f:
            return y
        if g > f:
            return None
        best = None
        for lo, hi in ranges(y):
            if lo > hi:
                continue
            if compute(y + (lo,)) > f:
                break
            a, b = lo, hi + 1
            while a + 1 < b:
                i = (a + b) // 2
                if compute(y + (i,)) <= f:
                    a = i
                else:
                    b = i
            best = a
            if a < hi:
                break
        if best is None:
            return None
        y += (best,)
    return None


def from_form(f, limit=None):
    if len(f) < 2:
        return (1,) if f else ()
    d, t = f[1][0][1]
    a = d + 2 + int(bool(t))
    if a < 3:
        return None
    return search(
        f,
        (1, a),
        lambda y: ((3, maximum(y)),),
        lambda y: form(w.encode(y, check=False)),
        atom_count(f) if limit is None else limit,
    )


def invert(b, *, check=True, limit=None):
    seq = []
    for v in blocks.split_bt(tuple(b), check=check):
        y = from_form(gr.encode(v, check=False), limit)
        if not y:
            raise ValueError("未能在分支式的本次搜索范围内重建 Y 词")
        seq.append(y)
    t = blocks.pack_y(seq)
    if check and not w.standard(t):
        raise ValueError("重建结果不是标准 Y 词")
    return t


def translate(t, bt=False, *, limit=None):
    t = tuple(t)
    try:
        if bt:
            y = invert(t, limit=limit)
            if predict(y) != t:
                raise ValueError("未通过两侧回写")
            return y
        b = predict(t)
        if invert(b, limit=limit) != t:
            raise ValueError("未通过两侧回写")
        return b
    except (KeyError, IndexError, ArithmeticError) as exc:
        raise ValueError("分支式无法配齐这一组以前的实号") from exc
