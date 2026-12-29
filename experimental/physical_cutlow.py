"""只用未补首截本身及其根的原费用，执行保序的最低挂接。"""
from __future__ import annotations
from collections import Counter

from low.native_bt import _copy, _word, show_bt
from full.embedding import bt_standard
from experimental import graded_static as g, pulse_caps as p, graded_letters_caps as c, graded_preledger as pl
if __package__:
    from .physical_reverse_checks import cells
else:
    from physical_reverse_checks import cells


def stop(B, x, s):
    """在已经截过的片上，找唯一的真实末触所在列的层深。整树前停视作没有保留触点。"""
    d, tail = c.split(s[-1])
    lo = s[:-1]+(c.ref(x,d-1),) if d and not tail else s
    def first(f,k,active):
        for i,C in enumerate(f):
            full=False
            for j,((r,h),W) in enumerate(zip(C,p.weights(C,k))):
                if r in active and lo<=W<=s:
                    assert W==lo and j+1==len(C) and i+1==len(f)
                    return 0
                if h:
                    n=first(h,k+1,active.copy())
                    if n is not None:
                        assert j+1==len(C) and i+1==len(f)
                        return n+1
                if r in active and W>s:
                    full=True
            if full:
                active.add(k)
            k+=1
        return None
    return first(B,x+1,{x})


def lift(B,paths,parent,level=None,st=None):
    """先做真内价，再对本层从右至左，仅略过触点所在及真正包住它的列。"""
    n=len(paths)
    out=[]
    for i,C in enumerate(B):
        paths=g.append(paths,C)
        S=[]
        for j,(r,h) in enumerate(C):
            v=level-1 if i+1==len(B) and j+1==len(C) and level else None
            S.append((r,lift(h,paths,None,v,st) if h else ()))
        out.append(tuple(S))
    T=tuple(out)
    for i in range(len(T)-1,-1,-1):
        z=n+i
        if not paths[z] or not T[i][0][1]:
            continue
        if level is not None and i+1==len(B):
            if st is not None:st['path']+=1
            continue
        r=T[i][0][0]
        assert r>=n or r==n-1 and parent is not None
        force=g.low_gate(T[i],z,T[r-n] if r>=n else parent)
        if force is None:
            continue
        before=T
        T=c.wrap(T,i,z,T[i],force,False)
        if st is not None and T!=before:st['wrap']+=1
    return T


def undo(B, paths, parent, level=None):
    """截后片的显式反向。开放的内价只在写回结果里改变，记录保留收到的原费。"""
    n=len(paths)
    i=0
    out=[]
    while i<len(B):
        C=B[i]
        paths=g.append(paths,C)
        z=n+i
        marked = level is not None and i+1==len(B)
        if not marked and paths[z] and C[0][1]:
            r=C[0][0]
            assert r>=n or r==n-1 and parent is not None
            force=g.low_gate(C,z,B[r-n] if r>=n else parent)
            if force is not None:
                B=c.wrap(B,i,z,C,force,True)
            assert not (level is not None and i+1==len(B))
        row=[]
        for j,(r,h) in enumerate(C):
            v=level-1 if marked and j+1==len(C) and level else None
            row.append((r,undo(h,paths,None,v) if h else ()))
        out.append(tuple(row))
        i+=1
    return tuple(out)


def change(c0,path):
    return tuple((r,g.low(h,False,path) if h else ()) for r,h in c0)


def wave(s,x,path):
    return tuple(p.price(g.low(p.mount(w,x),False,path),x) if w else () for w in s)


def image(v,s,A,st):
    x=v.x
    X=change(v.c,v.path)
    F=lift(A,v.path,X)
    h=wave(s,x,v.path)
    assert p._high(F,0,x,h,x+1)==len(F)
    raw=c.cutthrough(A,x,s)
    bit=stop(raw,x,s)
    est=lift(raw,v.path,X,bit,st)
    need=c.cutthrough(F,x,h)
    assert stop(need,x,h)==bit
    assert undo(need,v.path,X,bit)==raw
    assert need==est, ('cut',x,s,bit,h,show_bt(A),show_bt(raw),show_bt(F),show_bt(est),show_bt(need))
    st['direct']+=raw!=A and bit is None
    st['hits']+=bit is not None
    st['deep']+=bool(bit)
    st['affected']+=F!=A
    st['moved']+=F!=A and bit is not None
    st['changed']+=s!=h
    st['naive_failure']+=bit is not None and lift(raw,v.path,X)!=est
    st['trials']+=1
    return raw,est


def test(v,s,st,*,adverse=False):
    x=v.x
    j=p._high(v.body,0,x,s,x+1)
    A=v.body[:j]
    if not A and not adverse:
        return
    if not adverse:
        raw,est=image(v,s,A,st)
    R=g.port(v.c,x,s)
    if R is None or s==v.pure or j==len(v.body):
        return
    y=x+j+1
    B=v.body[j]
    if B!=c.target(s,x,R,x,y):
        return
    k=p._high(v.body,j+1,y,s,x+1)
    if k==j+1:
        return
    if adverse:
        raw,est=image(v,s,A,st)
    a=v.path
    for C in v.body[:j+1]:
        a=g.append(a,C)
    from types import SimpleNamespace
    u=SimpleNamespace(x=y,path=a,c=B)
    b,i=image(u,s,v.body[j+1:k],st)
    cmp=lambda a,b:(a>b)-(a<b)
    left=cmp(b,_copy(raw,x,y-x))
    right=cmp(i,_copy(est,x,y-x))
    assert left==right and (adverse or left<=0), ('comparison',x,y,s,left,right)
    if left>0:
        st['reverse']+=1
        st['reverse_changed']+=est!=raw or b!=i
    st['pairs']+=1
    st['equal']+=left==0
    st['dynamic']+=s!=wave(s,x,v.path)


def pure(z,d):
    return (((z,()),(z,())),)*d


def pending(k,n):
    """裸停在真正最内价，天真地给截后结果补低接就会错。"""
    ref=lambda z,d: pure(z,d)+(((z,()),(0,())),)
    return ((),((0,ref(1,n)),(0,pure(1,k-1)+(((1,()),(0,ref(1+k,k-1))),))))


def charged(d,k,t,j,kind):
    def fee(z):
        w=z+d
        return pure(z,d-1)+(((z,()),(0,pure(w,k))),((w,pure(w+1,k-1)+(((w+1,()),(w,())),)),)+((w,()),)*t)
    n=max(d,k)+2
    start=((),)+tuple(((r-1,pure(r,n+j-r)),)for r in range(1,j+1))
    def part(x,b):
        return (((x,pure(b,d)),),((b,fee(b+1)),))
    if kind==0:
        return start+part(j,j+1)
    if kind==1:
        return start+(((j,fee(j+1)),(j,()),(j,())),)
    if kind==2:
        return start+part(j,j+1)+(((j,fee(j+3)),(j-1,pure(j+3,n))),)+part(j+3,j+4)
    return start+(((j,pure(j+1,d)),),((j+1,fee(j+2)),(j+1,()),))


def cases(d,n,seed,mode):
    if mode==8:
        for k in range(1,d+1):
            for u in range(k,k+n):
                b=pending(k,u)
                assert bt_standard(b) and g.upper(b)==b
                yield b
    elif mode==9:
        for i in range(1,d+1):
            for j in range(1,n+1):
                for k in range(2,4):
                    for r in range(1,4):
                        for a in range(4):
                            b=charged(i,k,r,j,a)
                            if bt_standard(b):
                                yield b
    else:
        yield from pl.cases(d,n,seed,mode)


def audit(d=2,n=100,seed=52,mode=0,lim=82):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or not bt_standard(b):
            continue
        t=g.upper(b)
        if len(tuple(_word(t)))>lim:
            continue
        try:
            for v,S in cells(t):
                if not v.path[v.x]:
                    continue
                for s in g.local_list((v.c,)+v.body,0,v.x):
                    if mode==9 and s==wave(s,v.x,v.path):
                        continue
                    test(v,s,st)
            st['terms']+=1
        except Exception:
            print('failed',show_bt(b),show_bt(t),flush=True)
            raise
    return dict(st)


def loose(n=4):
    if __package__:
        from .physical_reverse_checks import b_test,check_root
        from .physical_shells import candidates
    else:
        from physical_reverse_checks import b_test,check_root
        from physical_shells import candidates
    st=Counter()
    for t in candidates(((),),n,n,Counter(),True):
        try:
            a=tuple(cells(t))
            for v,S in a:
                b_test(v,S,Counter())
                check_root(v,Counter(),True)
            Y=g.low(t[1:])
            if g.low(Y,True)!=t[1:]:
                continue
        except (IndexError,ValueError):
            continue
        st['entered']+=1
        for v,S in a:
            if v.path[v.x]:
                for s in g.local_list((v.c,)+v.body,0,v.x):
                    test(v,s,st,adverse=True)
    return dict(st)


if __name__=='__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='loose':
        print(loose(int(sys.argv[2])))
    else:
        print(audit(*map(int,sys.argv[1:])))
