"""在旧地址及带晚名的等余列上检查低接桥。含按 ≥Q 取得的额外匹配。"""

from collections import Counter

from low.native_bt import _copy, _key, _word, show_bt

from . import graded_preledger as pl
from . import graded_static as ph
from . import physical_exits as ex
from . import pulse_caps as pc
from .graded_surface_cut import children


def body(x):
    stop = pc._high(x.tree, 1, x.x, pc.SINGLE, x.x)
    return x.tree[1:stop]


def verify(x, z, j, Q, S, st):
    if Q <= pc.BASE or not x.active or not z.active:
        return
    letter = ex.kind(x, z, Q)
    if letter not in ("late", "paid", "gap"):
        return
    V = body(z)
    if not V:
        return
    A = body(x)
    assert A and _key(V, z.x) < _key(A, x.x)
    seq = ph.paths(tuple(k.raw for k in S[1:]) + (z.raw,), ph.names.ROOT)
    v = children(V, z.raw, seq)
    a = children(A, x.raw, seq[: x.x + 1])
    assert _key(v, z.x) < _key(a, x.x)
    p = z.raw[j][0]
    while True:
        r = S[p]
        k = r.after(Q)
        y = r.raw[k][0] if k < len(r.raw) else -1
        if y < x.x:
            break
        p = y
    st["extra path"] += p != x.x
    st["empty"] += j + 1 == len(z.raw)
    st["changed"] += a != A or v != V
    st[letter] += 1
    # 只检查较晚正文尚未与移号后的早正文分歧时的根。
    k = i = 0
    while i < len(A) and k < len(V):
        F = A[i]
        G = V[k]
        if _key((F,), x.x) != _key((G,), z.x):
            break
        Y = pc._force(G, z.x, z.x + k + 1)
        assert Y >= Q
        assert ph.low_gate(F, x.x + i + 1, x.raw) == ph.low_gate(G, z.x + k + 1, z.raw)
        st["same"] += 1
        st["at Q"] += Y == Q
        ti = ph._end(A, i + 1, x.x + i + 1)
        tk = ph._end(V, k + 1, z.x + k + 1)
        if _copy(A[i:ti], x.x, z.x - x.x) != V[k:tk]:
            break
        i, k = ti, tk


def inspect(t, st):
    for x, z, j, Q, S in ex.pairs(t, extra=True):
        verify(x, z, j, Q, S, st)


def audit(d=3, n=300, seed=661, mode=0, limit=104, after=500):
    st = Counter()
    seen = set()
    for t in pl.cases(d, n, seed, mode):
        if t in seen or not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        seen.add(t)
        u = ph.upper(t)
        if len(tuple(_word(u))) > after:
            continue
        try:
            inspect(u, st)
        except Exception:
            print("FAIL", show_bt(t), show_bt(u), flush=True)
            raise
        st["cases"] += 1
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
