"""直接以物理列决定所有保护门。只在最后转低接时借用 Y 的行账单。"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from typing import NamedTuple
from low.native_bt import _copy, show_bt
from experimental import graded_letters_caps as g, pulse_caps as p, graded_named as named
from experimental.move_caps import _first, _end


class Receipt(NamedTuple):
    cut: tuple
    rest: tuple


@lru_cache(maxsize=65536)
def fine(u, W):
    for j, h in enumerate(W):
        if g.earlier(h, u):
            continue
        d, _ = g.split(h)
        if h != g.ref(u, d):
            return True
        tail = W[j+1:]
        return bool(tail) and not (
            len(tail) == 1 and tail[0] and not g.split(tail[0])[1]
        )
    return False


@lru_cache(maxsize=65536)
def cap(c, z):
    for j, ((u, _), W) in enumerate(zip(c, p.weights(c, z))):
        if fine(u, W):
            return Receipt(W, g.data(c[j+1:], z))
    return None


def pure(t, i, q):
    if not (i + 1 < len(t) and t[i+1] and t[i+1][0][0] == q):
        return None
    C = p.grade(t[i], q) if t[i] else p.BASE
    V = p._force(t[i+1], q, q+1)
    if V > C:
        h = g.minus(C, V)[0]
        if h and h == V[0] and not g.split(h)[1]:
            return p.raise_grade(C, h)
    return None


def allowed(t, i, q, s):
    """非本列累计的一道物理门。None 和实际余段为空有区别。"""
    if s <= p.BASE or not all(g.earlier(h, q) for h in s):
        return None
    c = t[i]
    for j, ((u, _), w) in enumerate(zip(c, p.weights(c, q))):
        if w == s:
            return None
        if w > s:
            return Receipt(s, g.data(c[j:], q)) if fine(u, s) else None
    return None if pure(t, i, q) == s else Receipt(s, ())


def append(S, c):
    if not S:
        assert c == ()
        return named.ROOT
    path = named.next_chain(c, S, named.has(c, S))
    return S + (path,)


def head(m, q, z, short=False):
    return g.target(m.cut, q, m.rest, q, z, short)


def bare(t, S):
    if not t:
        return t
    for c in t:
        S = append(S, c)
    while len(t) > 1 and S[-2]:
        z = len(S)-2
        m = cap(t[-2], z)
        if not (m and m.rest and t[-1] == head(m, z, z+1, True)):
            break
        t, S = t[:-1], S[:-1]
    u, h = t[-1][-1]
    if h and h[0] != ((len(S)-1, ()),):
        t = t[:-1] + (t[-1][:-1] + ((u, bare(h, S)),),)
    return t


def close(t, S):
    if not t:
        return t
    for c in t:
        S = append(S, c)
    z = len(S)-1
    u, h = t[-1][-1]
    if h and h[0] != ((z, ()),):
        t = t[:-1] + (t[-1][:-1] + ((u, close(h, S)),),)
    while S[-1]:
        m = cap(t[-1], z)
        if not m or not m.rest:
            break
        c = head(m, z, z+1, True)
        S = append(S, c)
        z += 1
        t += (c,)
    return t


def cut(t, q, s, S):
    a = g.cutthrough(t, q, s)
    return t if a == t else close(a, S)


def crown(A, q, m, S, protected):
    y = q+1
    c = head(m, q, y, not A)
    if not A:
        return (c,)
    b = bare(A, S) if protected else A
    X = p._last(_copy(b, q, 1), q, m.cut, y+1)
    return (c,) + (close(X, append(S, c)) if protected else X)


def move(t, i, S, m, back, protected):
    q = len(S)-1
    s = m.cut
    force = bool(m.rest) and not protected
    j = p._high(t, i+1, q, s, q-i)
    z = q+j-i
    A = t[i+1:j]
    if not back:
        P0 = cut(A, q, s, S) if protected else ()
        if A == P0 and not force:
            return t
        U = crown(A, q, m, S, protected)
        if j < len(t) and t[j][0][0] == q:
            k = _end(t, j+1, q+1)
            if _copy(t[j:k], z, q+1-z) > U:
                U = ()
        return (t[:i+1] + P0 + _copy(U, q+1, len(P0))
                + _copy(t[j:], z, len(P0)+len(U)-len(A)))
    if not protected and A:
        raise ValueError(('late child', q, s))
    if j == len(t) or t[j] != head(m, q, z):
        if force:
            low = head(m, q, z, True)
            if j == len(t) or t[j] < low:
                raise ValueError(('missing minimum', q))
            if t[j] == low and _end(t, j+1, z) == j+1:
                return t[:j] + _copy(t[j+1:], z+1, -1)
        return t
    k = p._high(t, j+1, z, s, q-i)
    V = _copy(t[j+1:k], z, q+1-z)
    X, _ = _first(V, q)
    if protected:
        X = close(X, S)
    if X <= A and not force:
        return t
    if protected and cut(X, q, s, S) != A:
        raise ValueError(('incompatible prefix', q, s))
    end = _end(t, k, z)
    own = crown(X, q, m, S, protected)
    l = end if _copy(t[j:end], z, q+1-z) == own else j
    return t[:i+1]+X+_copy(t[l:],q+l-i,i+1+len(X)-l)


def top_step(t, i, S, back):
    if not S[-1]:return t
    q = len(S)-1
    m = cap(t[i], q)
    if not m:
        s = pure(t, i, q)
        if not s:return t
        m = Receipt(s, ())
    return move(t, i, S, m, back, False)


def top(t, S=(), back=False):
    base = len(S)
    i = 0
    while i < len(t):
        c = t[i]
        S = append(S, c)
        if not back:
            t = top_step(t, i, S, False)
        if any(h for _, h in c):
            d = tuple((u, top(h, S, back)) for u,h in c)
            t = t[:i]+(d,)+t[i+1:]
        i += 1
    if back:
        for i in reversed(range(len(t))):
            t = top_step(t, i, S[:base+i+1], True)
    return t


def action(t, i, S, H, back):
    path=S[-1]
    if not path:return t
    s=named.local(H,path[:-1])
    if s is None:return t
    m=allowed(t,i,len(S)-1,s)
    return move(t,i,S,m,back,True) if m else t


def wave(t, S, H, back):
    base=len(S)
    out=[];i=0
    while i<len(t):
        c=t[i];S=append(S,c)
        if back:t=action(t,i,S,H,True)
        out.append(tuple((u,wave(h,S,H,back) if h else h) for u,h in c))
        i+=1
    t=tuple(out)
    if not back:
        for i in reversed(range(len(t))):
            t=action(t,i,S[:base+i+1],H,False)
    return t


def orders(t,back=False,trace=None):
    last=None
    while True:
        for H in sorted(set(named.keys(t[1:])),key=p.key,reverse=not back):
            k=p.key(H)
            if last is None or (k>last if back else k<last):
                v=wave(t,(),H,back)
                last=k
                if v!=t:
                    if trace:trace(t,H,v)
                    t=v
                    break
        else:return t


def forward(t):
    return orders(top(t))


def reverse(t):
    return top(orders(t,True),back=True)


def inflate(t):
    T=forward(t)
    return ((),)+g.low(T[1:],(g.ROOT,),False)


def deflate(t):
    u=((),)+g.low(t[1:],(g.ROOT,),True)
    return reverse(u)


def audit(d=2,n=90,seed=884,mode=0):
    from experimental.graded_preledger import cases
    from full.embedding import bt_standard
    st=Counter()
    for t in cases(d,n,seed,mode):
        if not t or not all(t[1:])or not bt_standard(t):continue
        try:
            u=forward(t)
            st['largest']=max(st['largest'],len(u))
            assert reverse(u)==t
            c=g.outer(t,False)
            b=((),)+g.top(c[1:],(g.ROOT,),False)
            if b!=top(t):st['other_start']+=1
            assert g.orders(b,False,branches=True)==u
        except Exception:
            print('failure',show_bt(t),flush=True)
            raise
        st['terms']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
