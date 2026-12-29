"""给定有限有序旧名的低片局部许可，用足够高的纯价链同时实现。"""
from __future__ import annotations
from collections import Counter
from random import Random

from experimental.domain_checks import extend
from experimental import graded_static as g, graded_letters as main, pulse_caps as p, graded_support as sup
from experimental.move_caps import _end
from low.native_bt import _key,_word,show_bt
from full import template_weak as tw, double_code as dc, template_self as ts
from full.embedding import bt_standard
if __package__:
    from .physical_reverse_checks import Node, require, Outside, height_shape, scan
    from .physical_dense import classes,level
else:
    from physical_reverse_checks import Node, require, Outside, height_shape, scan
    from physical_dense import classes,level


def free(w,j):
    """0 到 j−1 为严格早名，j 为裸挂点。g_Q 到达旧名即终止。"""
    require(bool(w),'empty pack')
    def walk(f,S):
        line=[len(S)-1]
        prev={}
        for i,c in enumerate(f):
            z=len(S)
            require(c and c[0][0] in line, 'preorder')
            v=c[0][0]
            line=line[:line.index(v)+1]+[z]
            require(all(0<=a<z for a,_ in c),'address')
            require(all(b<=a for a,b in zip(c,c[1:])), 'payer or price')
            require(all(a!=j or (v==j and k==0 and not h) for k,(a,h) in enumerate(c)), 'mount')
            Z=Node(z,c,tuple(p.weights(c,z)),f[i+1:_end(f,i+1,z)],None,None,())
            body=_key((c,)+Z.body,z)
            if v in prev:require(body<=prev[v],'sibling')
            prev[v]=body
            for k,((u,_),Q) in enumerate(zip(c,Z.cum)):
                r=c[k+1][0] if k+1<len(c) else -1
                if r==u:continue
                while u>j:
                    x=S[u]
                    v=x.send(Q)
                    require(v>=r, 'path')
                    if v==r:
                        D=_key((c[k+1:],),z)
                        R=x.tail(Q)
                        require(D<=R,'residue')
                        if D==R:require(Z.key()<x.key(), 'kernel')
                        break
                    u=v
            S+=(Z,)
            for _,h in c:
                if h:
                    height_shape(h,z)
                    walk(h,S)
    walk(w,(None,)*(j+1))


def admissible(w,j):
    try:free(w,j)
    except Outside:return False
    return True


def mount(w,j,u,b):
    return tuple(tuple((a if a<j else u if a==j else a+b-j-1, mount(h,j,u,b)) for a,h in c) for c in w)


def place(code,sub,j,n=None):
    """令保留区相对根 0 代表实际第 j 个正锚。每份低片可向任意多个不同旧号收费。"""
    assert code[:2]==((),dc.HEAD)
    assert set(tw.names(code))==set(sub) and 0<j
    assert sorted(set(sub.values()))==[sub[k]for k in sorted(sub)]
    def insert(f,S,b):
        out=[]
        for c in f:
            if isinstance(c,tw.Weak):
                out.extend(mount(sub[c.name],j,S[c.parent],b+len(out)))
            else:
                z=b+len(out)
                out.append(tuple((S[v],insert(h,S+(z,),z+1)) for v,h in c))
                S+=(z,)
        return tuple(out)
    inner=(((j,()),(j,())),)+insert(code[2:],(j,j+1),j+2)
    if n is None:n=level(inner,j+1)+1
    return ((),)+tuple(((i-1,(((i,()),(i,())),)*(j-i+n)),) for i in range(1,j+1))+inner+(((0,()),)*3,)


def stream(j,m,f=()):
    if not m:return
    for w in extend(f,j+1):
        ok=admissible(w,j)
        yield w,ok
        if ok:yield from stream(j,m-1,w)


def order(j,m):
    h=next(classes(2))
    v=next(tw.names(h))
    st=Counter()
    old=()
    for w,ok in stream(j,m):
        if not ok and any(a==j and (h or i) for c in w for i,(a,h) in enumerate(c)):
            continue
        t=place(h,{v:w},j,n=m+1)
        st['tried']+=1
        if ok!=bt_standard(t):
            raise ArithmeticError(('admission',ok,show_bt(w),show_bt(t)))
        if ok:
            assert old<t
            old=t
            st['admissible']+=1
            st['multiple']+=len({a for _,_,a in _word(w) if 0<=a<j})>1
    return dict(st)


def stages(t,st):
    """只核当前实表算法的两个方向，保留原来每个双裸出口的真实前缀。"""
    h=sup.canonical(True,main._encode(t))
    t=main._decode(h)
    m=set(tw.names(ts.raw(True,h)))
    T=g.wave(t,None,False)
    U=g.post(T)
    W=((),)+g.low(U[1:])
    z=sup.collect(t)
    for f in (T,U,W):
        out=sup.collect(f)
        sup.cover(z,out,st)
        sup.cover(out,z,st)
        assert m==set(tw.names(ts.raw(True,main._encode(f))))
        st['phases']+=1
    sup.check_calls(True,h,(tip for tip,_,_ in z+out),st)
    assert g.deflate(W)==t


def audit(j=3,m=5,d=5,k=500,seed=857,turn=40):
    st=Counter()
    H=list(classes(d)); W=[w for w,ok in stream(j,m) if ok];rng=Random(seed)
    for _ in range(k):
        h=rng.choice(H)
        keys=sorted(set(tw.names(h)))
        sub=dict(zip(keys,sorted(rng.sample(W,len(keys)))))
        t=place(h,sub,j)
        try:
            assert bt_standard(t)
            scan(t,Counter(),'native',True)
            assert ts.stable(True,main._encode(t))
            U=g.upper(t)
            assert g.upper(U,True)==t
            if len(tuple(_word(U)))<=turn:
                stages(t,st)
                y=main.invert(t)
                assert main.predict(y)==t
                st['turn']+=1
            st['words']+=1
            st['packs']+=len(tuple(tw.names(h)))
            st['different']+=len(keys)>1
            st['many']+=any(len({a for _,_,a in _word(w) if 0<=a<j})>1 for w in sub.values())
        except Exception:
            print('failed',show_bt(t),h,sub,flush=True)
            raise
    return dict(st)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='order':print(order(*map(int,sys.argv[2:])))
    else:print(audit(*map(int,sys.argv[1:])))
