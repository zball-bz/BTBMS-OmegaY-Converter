"""出现 [x,x] 后的试验性水平计算。仅用于 self_charge。"""

from __future__ import annotations

from functools import lru_cache

from low import static_norm as st

from .canonical_scope import closed_copy, fields, implant, remap
from .reverse_open import DELTA, _encode, _gap, _map, _old_last, _unquote


def _shift(e, a, d):
    # 0 为早名，1 为宿主相对号，2 为局部前缀的强对角。
    return _map(e, lambda k: (k[0], k[1] + d) if k[0] != 1 and k[1] >= a else k)


@lru_cache(maxsize=65536)
def move(w, a, d):
    return tuple(_shift(e, a, d) for e in w)


def _inverse(tree, a, v):
    result = []
    for c in tree:
        row = []
        for (t, p), e in c:
            if t != 1 and a <= p < v:
                row.append(((t, a), ()))
                return tuple(result) + (tuple(row),), True
            h, gap = _inverse(e, a, v)
            name = (t, p + a - v) if t != 1 and p >= v else (t, p)
            row.append((name, h))
            if gap:
                return tuple(result) + (tuple(row),), True
        result.append(tuple(row))
    return tuple(result), False


def pull(w, a, v):
    result = []
    for e in w:
        h, gap = _inverse(e, a, v)
        result.append(h)
        if gap:
            return tuple(result), True
    return tuple(result), False


def copy(A, a, v, c):
    z = tuple(move(w, a, v - a) for w in c)
    return z[:a] + st.clip(A[v][a:], z[a]) + z[a:]


def paste(A, t, F):
    delta = len(F) - t
    out = list(F)
    for c in A[t:]:
        out.append(
            tuple(move(w, t, delta) for w in c[: min(t, len(F))])
            + ((),) * delta
            + tuple(move(w, t, delta) for w in c[t:])
        )
    return tuple(out)


def contains(k, a):
    return bool(k and k[0] and len(k[0][0]) >= 2 and k[0][0][1][0] == (0, a))


def minimal(A, a, v, c, s):
    r, k = st.winner(c)
    e = k[-1]
    name = e
    while name and name[-1][-1][1]:
        name = name[-1][-1][1]
    moved = copy(A, a, v, c)
    if (
        name
        and name[-1][-1][0] == (0, a)
        and s > st.ONE
        and _gap(_shift(e, a, v - a), v, s)
    ):
        m = move(k, a, v - a)
        q = m[:-1] + (_old_last(m[-1], a),)
        h = r + v - a if r >= a else r
        return st.clip(A[h], q) + (q,) + moved[h + 1 :]
    # 在 Δ 以上分列，旧根能被未删去的前一下级键引用。
    # 后继修正必须先将整条累计词移动，再取其前驱。
    if (
        r == a
        and k <= s
        and st.is_successor(k)
        and (not contains(k, a) or s >= (DELTA,))
    ):
        m = move(k, a, v - a)
        return (
            st.clip(A[a], m)
            + (m,)
            + st.clip(A[v][a + 1 :], m[:-1])
            + (m[:-1],)
            + moved[v + 1 :]
        )
    return moved


# 控制、选周期和水平拼接沿用 dynamic_norm 的判断，改用全列移号。
def scan(A):
    if len(A) < 3:
        return None
    a, w, h = st.gate(A, 1)
    for x in range(2, len(A)):
        v = a + (x - a - 1) // w * w
        f = x - v + a
        c = copy(A, a, v, A[f])
        if st.higher(c, A[x]):
            a, w, h = st.gate(A, x)
        elif c != A[x]:
            return a, w, h, x, v, f
    return None


def shortest(A):
    first = scan(A)
    if first is None:
        return None
    a, w, h, x, v, f = first
    for m in range(1, x):
        p, u, k = st.gate(A, m)
        if u >= w:
            continue
        for j in range(m + 1, x + 1):
            b = p + (j - p - 1) // u * u
            z = j - b + p
            c = copy(A, p, b, A[z])
            if j < x and c != A[j]:
                break
            if j == x and st.higher(A[j], c):
                a, w, h, v, f = p, u, k, b, z
    return a, w, h, x, v, f


def from_raised_prefix(A, f, m):
    if f == m:
        return True
    a, w, h = st.gate(A, f)
    for j in range(f + 1, m + 1):
        v = a + (j - a - 1) // w * w
        c = copy(A, a, v, A[j - v + a])
        need = A[j] if j < m else st.up(A, A[m])
        if st.higher(need, c):
            return False
        if j < m and c != need:
            a, w, h = st.gate(A, j)
    return True


def latest(A):
    first = scan(A)
    if first is None:
        return None
    for m in range(len(A) - 2, first[0] + first[1], -1):
        a, w, h = st.gate(A, m)
        for x in range(m + 1, len(A)):
            v = a + (x - a - 1) // w * w
            f = x - v + a
            c = copy(A, a, v, A[f])
            if st.higher(c, A[x]):
                break
            if c != A[x]:
                if from_raised_prefix(A, f, m):
                    return a, w, h, x, v, f
                break
    return first


def split(A, a, h, l):
    v = a + 1
    T = A[:v] + (A[a] + (h,),)
    T += tuple(copy(T, a, v, c) for c in A[v:l])
    T += (minimal(T, a, v, A[l], h),)
    return paste(A, l + 1, T)


def change(A, g, trace=None):
    a, w, h, x, v, f = g
    H = h[:-1]
    if not H:
        if trace is not None:
            trace.append((g, "sibling"))
        return paste(A, v, A[:a])
    c = A[x]
    suffix = []
    for i in reversed(range(v, x)):
        val, gap = pull(c[i], a, v)
        if gap or i == v and st.top(c[a:v]) > c[v]:
            if not gap:
                val = st.succ(val)
            u = st.clip(A[i + a - v], val) + (val,) + tuple(reversed(suffix))
            kind = "gap" if gap else "cross"
            break
        suffix.append(val)
    else:
        u = tuple(pull(j, a, v)[0] for j in c[:a]) + tuple(reversed(suffix))
        kind = "direct"
    F = A[:f] + (u,)
    J = minimal(A, a, v, u, H)
    b = st.child(A, x, a)
    more = x + 1 < len(A) and bool(A[x + 1][b])
    t = b if more or c != J else x + 1
    l = -1 if contains(H, a) else st.end(A, a, h)
    if trace is not None:
        trace.append(
            (
                g,
                kind,
                "keep" if t == b else "minimal",
                "split" if l >= t else "self" if contains(H, a) else "paste",
            )
        )
    return paste(split(A, a, h, l), a + 1, F) if l >= t else paste(A, t, F)


def _table(A):
    if not st.check(A):
        raise ValueError("祖先表不满足有序性")
    steps = 0
    fast = 2048 + 64 * len(A)
    while True:
        g = (latest if steps < fast else shortest)(A)
        if not g:
            return A
        A = change(A, g)
        steps += 1


def _forest(g, base=0):
    return tuple(
        tuple((p, _unquote(h, x)) for p, h in c) for x, c in enumerate(g, base)
    )


def normalize(T):
    raw = _encode(T)
    A = st.rows(raw)
    if st.parents(A) != raw:
        raise ValueError("记录父号回读不一致")
    B = _table(A)
    if not st.check(B):
        raise ValueError("回投后的水平表不合法")
    return _forest(st.parents(B))


def cap(x):
    return (((x, ()), (x, ())),)


@lru_cache(maxsize=32768)
def scope(T, x, *, graded=False):
    if graded:
        j = 0
        while j < len(T) and T[j] == cap(x)[0]:
            j += 1
        if j:
            tail = remap(T[j:], lambda p: p - j if p > x else p)
            body = _scope(tail, x, True)
            return cap(x) * j + remap(body, lambda p: p + j if p > x else p)
    return _scope(T, x, graded)


def _scope(T, x, graded):
    if not T or T == cap(x):
        return T
    E = sorted({p for p in fields(T) if p < x})
    k = len(E)
    names = {p: i for i, p in enumerate(E)}
    U = remap(T, lambda p: names[p] if p < x else p + (k - x))
    V = tuple(
        tuple((p, scope(H, j, graded=graded)) for p, H in c)
        for j, c in enumerate(U, k + 1)
    )
    if not E:
        P = closed_copy(V, 0)
        if P is None:
            raise ValueError("自足附高的宿主引用越界")
        W = implant(normalize(P), 0)
    else:
        l = k + 1
        # 每个辅助对角键严格高于真实 Δ。外层再包一重降序词。
        tau = [((((2, i), ()),),) for i in range(l)]
        prefix = tuple(tuple((tau[i],) for i in range(j)) for j in range(l))
        G = st.parents(prefix) + _encode(V, l)
        D = _table(st.rows(G))
        if D[:l] != prefix:
            raise ValueError("辅助前缀被移动")
        W = _forest(st.parents(D)[l:], l)
    return remap(W, lambda p: E[p] if p < k else p + (x - k))
