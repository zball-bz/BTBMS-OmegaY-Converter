"""检查每个实际位置在第一处未读满的标叶上的界及严格转交。"""
from __future__ import annotations

from collections import Counter
from random import Random
from functools import lru_cache
from full.lower_row import Bundle,Tier,gr,B,w
from .bundle_cover import strength,sample
from .fork_neighbor_checks import val
from .fork_rows_cover import word,o
from .sibling_checks import rel,body
from low.native_bt import bt_step,_prefix,_word

def quote(q,p,n=1):
    if q.phase=='-':return val(q.d,q.j-1,p)+word((q.k-1,)*n)
    return val(q.d,q.h,p)+word( (q.k,) if q.phase=='+' and q.t>=0 else ())

def col(z,k,x,g,p):
    return z.labels[k].row(p,g,x)

def restored(z,q,p,g,x):
    E=q.row(p,g,x)[:-1]
    tail=gr.rest(z.first.main(p,g),g,E,x)
    return E+gr._move((tail,),lambda i:i+x-g if i>=g else i)[0]

@lru_cache(maxsize=18000)
def pieces(z,p,g,u):
    return tuple(col(z,k,g+1+k-z.hidden,g,p) for k in range(z.hidden,u))

def alias_score(z,p,g,u,T):
    width=u-z.hidden+1
    C=z.labels[u]
    j=0
    while (j+1)*width<=len(T):
        x=g+j*width
        left=T[j*width:(j+1)*width]
        if left!=pieces(z,p,x,u)+(restored(z,C,p,x,x+width),):break
        j+=1
    return j

def groups(z,p,T):
    if z.leaf or z.last.phase!='+':return 0
    width=z.m+1-z.hidden
    k=0
    while len(T)>=(k+1)*width:
        x=p+k*width
        g=x+1
        if T[k*width:(k+1)*width]!=(z.first.main(x,g),)+pieces(z,x,g,z.m-1)+(z.last.row(x,g,x+width)[:-1],):break
        k+=1
    return k

def quota(q,p,g,x,row):
    if not row:return 1
    v=val(q.d,q.j-1,p)
    W=tuple(gr.key(h,x)for _,h in row)
    if W[:len(v)]!=v:return 1
    k=1
    for a,h in row[len(v):]:
        if a!=g or h!=(q.k-1,()):break
        k+=1
    return k

def score(z,p,g,T):
    u=z.hidden
    while u<z.m:
        i=u-z.hidden
        if len(T)<=i or T[i]!=col(z,u,g+i+1,g,p):break
        u+=1
    k=0
    i=u-z.hidden
    if u<z.m:
        X=z.labels[u]
        if i<len(T):assert T[i]<col(z,u,g+i+1,g,p),(u,k,p,g,T)
        if X.phase=='=':k=alias_score(z,p,g,u,T)
        if X.phase=='-':k=quota(X,p,g,g+i+1,T[i] if i<len(T)else ())
    return u,k

def audit(z,n,t,st):
    M=t
    x0=z.last
    if z.leaf:raise ValueError
    N=z.m
    assert N>z.hidden
    L=z.last
    def layer(f,pre):
        a=len(pre)
        stack=list(pre)
        for j,c in enumerate(f):
            x=a+j
            T=body(f,j,a)
            assert T<=gr._move(M[1:],lambda i:i+x)
            l=groups(z,x,T)
            assert l<=n
            st['points']+=1
            stack.append((None,l,T))
            W=()
            for t0,(p,h) in enumerate(c):
                W=o.add(W,gr.key(h,x))
                limit=strength(z.first,p)
                assert W<=limit,(x,p,h,W,limit)
                if W==limit:
                    assert t0==len(c)-1
                    i,b=score(z,p,x,T)
                    assert i<N,(i,N)
                    if i+1==N:
                        if L.phase=='=':assert b<=n
                        elif L.phase=='-':assert b<=n+1
                    stack[x]=((p,i,b),l,T)
                    st['sat']+=1
                st['slot']+=1
                obj,lv,P=stack[p]
                if obj:
                    s,i,b=obj
                    if p>=a and x<=p+i-z.hidden:
                        assert not T
                        assert c==col(z,x-p-1+z.hidden,x,p,s)
                        st['seen']+=1
                    else:
                        q=z.labels[i]
                        if q.phase=='-':
                            assert W<quote(q,s,b),(z,x,p,s,i,b,W,quote(q,s,b),P)
                            st['short']+=1
                        else:
                            E=quote(q,s)
                            assert W<=E,(z,x,p,s,i,W,E,P)
                            if W==E:
                                right=c[t0+1:]
                                if q.phase=='=':
                                    cap=restored(z,q,s,p,x)
                                    req=tuple((t,h0) for t,h0 in cap if t==s)
                                    assert right<=req and all(u==s for u,_ in right),(x,p,s,W,right,req)
                                    if right==req:
                                        st['alias']+=1
                                        assert score(z,s,x,T)<(i,b),(z,s,x,T,p,P,i,b,score(z,s,x,T))
                                        if i+1!=N:st['inner_alias']+=1
                                else:
                                    full=q.row(s,p,x)[:-1]
                                    req=tuple((t,h0)for t,h0 in full if t==s)
                                    assert right<=req and all(u==s for u,_ in right)
                                    if right==req:
                                        off=i-z.hidden
                                        direct=p+off+1
                                        assert P[off]==q.row(s,p,direct)[:-1]
                                        upper=body(P,off,p+1)
                                        assert rel(T,x,(s,p))<=rel(upper,direct,(s,p)),(T,upper)
                                        assert rel(T,x)<rel(stack[s][2],s)
                                        st['envelope']+=1
                                        if direct!=x or p<a:st['indirect']+=1
                                        if i+1==N:
                                            assert l<stack[s][1]
                                            st['drop']+=1
                                        elif l>=stack[s][1]:st['short_equal']+=1
                if h[1]:layer(h[1],stack)
    return layer

def test(a=4,N=80,L=35,m=5,seed=914):
    st=Counter()
    r=Random(seed)
    for z in sample(a,m,N,r):
        for n in range(1,4):
            B=bt_step(z.bt(),n+int(z.last.phase=='-' and z.last.j==z.last.k and z.last.k>1))
            check=audit(z,n,gr.encode(B),st)
            path=[n]
            for j in range(L):
                if not B:break
                f=gr.encode(B,check=False)
                try:check(f,[])
                except:
                    print('bad',z,z.last,path,gr.format_compact(f)[:415],flush=True);raise
                st['tables']+=1
                k=r.choice((0,0,0,1,1,2,3));path.append(k)
                B=bt_step(B,k)
                size=len(tuple(_word(B)))
                if size>310 or size>19 and r.random()<.13:B=_prefix(B,r.randint(12,min(158,size)))
        st['cases']+=1
    print(st,flush=True)

if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

