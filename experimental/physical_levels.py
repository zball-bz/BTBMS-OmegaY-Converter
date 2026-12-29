"""高和保护移位对次数上端的精确自然性，最低挂接只需保持若干相邻对。"""
from __future__ import annotations

from collections import Counter
from random import Random

from low.native_bt import _word, _copy, parse_bt, show_bt
from full import grades as gr, grade_order as go
from full.embedding import bt_standard
from experimental import graded_static as G, graded_letters_caps as C
from experimental import pulse_caps as pc, graded_preledger as pl
if __package__:
    from .physical_reverse_checks import cells
else:
    from physical_reverse_checks import cells


def levels(t):
    return {(m+1)//2 for m in go.marks(gr.encode(t, check=False))} | {0}


def change(t, f):
    return go.right(t, f.__getitem__, check=False)


def edges(U, *, live=True, after=False):
    """返回低接前已经知道的实际敏感对。只检查公用正根。"""
    for v, _ in cells(U):
        if not v.x or not v.path[v.x] or not v.c[0][1]:
            continue
        z = v.x
        p = v.c[0][0]
        n = 0
        while n < len(v.c) and v.c[n][0] == p:
            n += 1
        V = tuple(pc.price(h, z) for _, h in v.c[:n])
        i = next((k for k, h in enumerate(V) if not C.earlier(h, p)), n)
        if i+1 >= n:
            continue
        d, _ = C.split(V[i])
        e, suffix = C.split(V[i+1])
        if V[i] != C.ref(p, d) or suffix or e and i+2 == n:
            continue
        assert e <= d
        k = d+1
        if not live:
            yield e, k
            continue
        # 若松开邻接条件，下式就是相应低口的强制值。
        h = i+1+int(e > 0)
        force = bool(V[h]) or h+1 < len(v.c)
        W = v.body
        if after and e+1 < k:
            full = ((z, ()),) + _copy((v.c,), z, 1)[0]
            if W and W[0] == full:
                leaf = len(W) == 1 or W[1][0][0] != z+1
                if force and leaf or not leaf and pc._force(W[1],z+1,z+2)>pc.SINGLE:
                    yield e,k
            continue
        if W and pc._force(W[0], z, z+1) > pc.SINGLE:
            yield e, k
        elif force:
            full = ((z, ()),) + _copy((v.c,), z, 1)[0]
            if len(W) < 2 or W[0] != full or W[1][0][0] != z+1:
                yield e, k


def commute(U, f):
    return all((e+1 == k) == (f[e]+1 == f[k]) for e, k in edges(U))


def scale(code, f):
    """只改已经收起的次数，不展开。f 保持实际用到的各个上端的严格次序。"""
    names = set(go.marks(code)) | {0}
    A = sorted({(u+1)//2 for u in names})
    B = [f[u] for u in A]
    if B[0] != 0 or any(type(x) is not int for x in B) or any(x>=y for x,y in zip(B,B[1:])):
        raise ValueError('需要保持 0 和严格次序的上端表')
    return go.rename(code, {u:2*f[(u+1)//2]-(u%2) for u in names})


def compact(code, *, back=False, upper=False):
    """只在名次数至多两倍的短表上展开实列。参数和结果均为 full.grades 压缩表示。"""
    A = sorted({(u+1)//2 for u in go.marks(code)} | {0})
    f = {0:0}
    for x,y in zip(A,A[1:]):
        f[y] = f[x] + (1 if upper else min(2,y-x))
    short = scale(code, f)
    t = gr.decode(short)
    if not t or t[0] or any(not c for c in t[1:]) or gr.encode(t,check=False) != short:
        raise ValueError('要求一枚外空根的规范次数表')
    out = G.upper(t,back) if upper else G.deflate(t) if back else G.inflate(t)
    return scale(gr.encode(out,check=False), {v:k for k,v in f.items()})


def recipe(t, f):
    """用上端名次计算最高和保护两步，低接只在放回真次数以后办理。"""
    R = change(t, f)
    J = G.upper(R)
    U = change(J, {v:k for k, v in f.items()})
    return ((),) + G.low(U[1:])


def check(t, f, st):
    T = G.wave(t, None, False)
    U = G.post(T)
    W = ((),) + G.low(U[1:])
    assert levels(t) == levels(T) == levels(U) == levels(W)
    assert set(edges(U)) == set(edges(W,after=True))
    assert set(edges(U,live=False)) == set(edges(W,live=False))
    h, k, l, m = [change(A, f) for A in (t, T, U, W)]
    assert G.wave(h, None, False) == k and G.wave(k, None, True) == h
    assert G.post(k) == l and G.post(l, True) == k
    n = ((),) + G.low(l[1:])
    assert (n == m) == commute(U, f), ('low', f, show_bt(U), show_bt(l), show_bt(n), show_bt(m))
    assert ((),) + G.low(n[1:], True) == l
    assert recipe(t, f) == W
    assert levels(n) == set(f.values())
    st['total'] += 1
    st['top'] += t != T
    st['post'] += T != U
    st['changed_gate'] += any((e+1 == k) != (f[e]+1 == f[k]) for e, k in edges(U, live=False))
    st['changed_tree'] += n != m


def assignments(t, rng):
    ranks = sorted(levels(t))
    squash = {j:i for i, j in enumerate(ranks)}
    if ranks[-1]+1 > len(ranks):
        yield squash
    yield {j:2*i for i, j in enumerate(ranks)}
    if len(ranks) > 2:
        F = {0:0}
        for i, j in enumerate(ranks[1:]):
            F[j] = F[ranks[i]] + rng.choice([1, 2, 3])
        yield F


def audit(d=2, n=160, seed=761, mode=0, lim=92):
    st = Counter()
    rng = Random(seed)
    for t in pl.cases(d, n, seed, mode):
        if not t or not all(t[1:]) or not bt_standard(t) or len(tuple(_word(t))) > lim:
            continue
        try:
            for f in assignments(t, rng):
                check(t, f, st)
        except Exception:
            print('failed', show_bt(t), f, flush=True)
            raise
    return dict(st)


def small(m):
    from experimental.domain_checks import extensions
    st = Counter()
    rng = Random(0)
    for t in extensions(((),), m):
        for f in assignments(t, rng):
            check(t, f, st)
    return dict(st)


def tall(d=2, n=80, seed=921, exponent=120):
    st = Counter()
    for t in pl.cases(d,n,seed,0):
        if not t or not all(t[1:]) or not bt_standard(t) or len(tuple(_word(t)))>75:
            continue
        F = {x:x*10**exponent for x in levels(t)}
        code = scale(gr.encode(t,check=False),F)
        for upper in (False,True):
            out = compact(code,upper=upper)
            assert compact(out,back=True,upper=upper)==code
            st['upper' if upper else 'all']+=1
            st['max_upper']=max(st['max_upper'],max((u+1)//2 for u in go.marks(out)) if len(out)>1 else 0)
            if upper:
                assert out==scale(gr.encode(G.upper(t),check=False),F)
            else:
                st['extra_low']+=out!=scale(gr.encode(G.inflate(t),check=False),F)
    return dict(st)


if __name__ == '__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1] == 'small':
        print(small(int(sys.argv[2])))
    elif len(sys.argv)>1 and sys.argv[1] == 'tall':
        print(tall(*map(int, sys.argv[2:])))
    else:
        print(audit(*map(int, sys.argv[1:])))
