"""每个正次数的第一个复制点。见 ridge.md。"""

from __future__ import annotations
from random import Random
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt
from .cnf_upper import _shift, K, I
from .chain_guard import _rel, _rows


def pair(d):
    if type(d) is not int or d < 0:
        raise ValueError("需要非负的次数偏移")
    a = d + 3
    return ((1, a, 1 + (a - 1)*a*(a + 4)//6),
            ((), ((0, K(1, 1)*d + K(1, 0)), (0, K(1, 1)*d + I(1)))))


def to_bt(y):
    y = tuple(y)
    if len(y) == 3 and y[0] == 1 and type(y[1]) is int and y[1] >= 3:
        yy, b = pair(y[1] - 3)
        if yy == y:
            return b
    raise ValueError("不是本族的第一复制点")


def to_y(b):
    if len(b) == 2 and len(b[1]) == 2 and b[1][0][1]:
        y, bb = pair(len(b[1][0][1]) - 1)
        if bb == b:
            return y
    raise ValueError("不是本族的第一复制点")


def rates(A, d):
    """只对最高首根 p 的直接实高点 q 定号。"""
    ret = {}
    for q,c in enumerate(A):
        for p,h in enumerate(c):
            H = wy.extend((), p, d + 1)
            if h == H:
                assert max(c) == H
                assert all(t < H for t in c[p+1:])
                ret[p,q] = 1 + sum(c[t] >= wy.extend(H, t, d)
                                    for t in range(p + 1,q) if (p,t) in ret)
    return ret


def price(h,d,r,N):
    if not h:
        return ()
    a = wy.pairs(h)
    p,e = a[0]
    assert e <= d + 1
    start = ((2*d+1,p),)
    same = ((2*d,0),)
    if e > d:
        if len(a)==1:
            return start + same*(N + 2)
        q,j = a[1]
        n = r[p,q]
        if j==d and len(a)==2:
            return start + same*(n+1)
        start += same*n
    elif len(a)==1 and e==d:
        return start + (same if d else ())
    result = []
    for i in range(d-1,-1,-1):
        q = next((s for s,j in a if j<=i),None)
        result.append((2*i+2,0) if q is None else (2*i+1,q))
    return start + tuple(result)


def _test(y,d,N,n):
    A,_,a = wy.cut(y)
    r = rates(A,d)
    assert max(r.values(),default=0) <= N
    for row in wy.rows(y):
        v = [price(h,d,r,N) for h,p in row]
        assert all(u < z for u,z in zip(v,v[1:])), (y,d,row,v)
        assert all(not k%2 or q<=p for (_,p),m in zip(row,v) for k,q in m)
    z = wy.step(y,n)
    B = wy.encode(z)
    s = rates(B,d)
    assert max(s.values(),default=0) <= N
    if a<0:
        return z
    width = len(y)-1-a
    for j in range(1,n+1):
        e = j*width
        for p,q in r:
            if q>=a and q<len(y)-1:
                assert s[p+(p>=a)*e,q+e]==r[p,q]
        for i in range(a,len(y)-1):
            for h in A[i]:
                assert price(wy.moved(h,a,e),d,s,N)==_shift(price(h,d,r,N),a,e)
    return z


def _guard(b,d,r):
    for v in _rows(b):
        for (p,h),w in zip(v.col,v.steps):
            L = _rel(K(v.x,v.x)*d,v.x)
            cap = _rel(K(v.x,v.x)*d+K(v.x,p),v.x)
            assert w <= (cap,) + (L,)*r, (b,d,r,v.x,p,w)


def verify(degrees=4, trials=32, seed=74411):
    rng = Random(seed)
    ny=nb=0
    for d in range(degrees):
        y,b = pair(d)
        assert wy.standard(y) and bt_standard(b)
        assert to_bt(y)==b and to_y(b)==y
        print("核对", y, show_bt(b), flush=True)
        for k in range(trials):
            m = k%4+1
            z = wy.step(y,m-1)
            assert max(rates(wy.encode(z),d).values()) == m
            for j in range(6):
                if len(z)<2 or len(z)>24 or max(z)>2200:
                    break
                if rng.random()<.5:
                    z = z[:-1]+(rng.randint(max(1,z[-1]-7),z[-1]),)
                z = _test(z,d,m,rng.choice((0,1,1,2)))
                ny+=1
            r = k%5+1
            g = bt_step(b,r)
            assert g[1][0]==b[1][0] and g[1][1:]==((0,K(1,1)*d),)*r
            for j in range(15):
                if not g or len(repr(g))>1800:
                    break
                _guard(g,d,r)
                nb+=1
                g = bt_step(g,rng.choice((0,0,1,1,2,3)))
    print("Y 取支", ny, "BT 表", nb)
    return ny,nb


if __name__ == "__main__":
    import sys
    verify(*map(int,sys.argv[1:]))
