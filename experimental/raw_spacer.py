"""在真实父列上复制连续独立段，以及挂到整段以前的插列。"""
from low.native_bt import bt_step,_copy
from full import grades as gr
from random import Random
from collections import Counter

def spacer(f,p,cut):
    return f[:p+1]+(tuple((p,(k,()))for k in cut),)+gr._copy(f[p+1:],p,1)

def independent(f,c,b):
    return f[:b+1]+_copy(f[c:],c,b-c+1)

def verify(f,p,cut,m,st):
    B=gr.decode(f)
    Y=gr.decode(spacer(f,p,cut))
    C=bt_step(B,m)
    V=bt_step(B,m+1)
    n=len(C)
    assert V[:n]==C
    c=p+1
    z=n
    while z>c:z=V[z][0][0]
    assert z==c
    U=independent(V,c,n-1)
    assert U[:n]==C
    h=tuple((p,(((n,()),(n,())),)*k)for k in cut)
    assert U[n][:len(h)]==h and U[n][len(h)][0]==p
    T=C+(h+((p,()),),)
    x=bt_step(T,1)
    assert len(x)==2*n-p
    y=x[:p+1]+_copy(x[n:],n,p+1-n)
    assert y==bt_step(Y,m)
    st['replace']+=1
    st['cols']+=len(x)

def run(N=180,seed=125):
    try:from .direct_pivot import sample
    except ImportError:from direct_pivot import sample
    st=Counter();rng=Random(seed)
    for _ in range(N):
        v=sample(rng)
        n=rng.randint(1,3)
        f=v.btstep(n+len(v.prefix))
        for j in range(n,-1,-1):
            p=(j+len(v.prefix))*(v.m+1)
            for m in (1,2,3):verify(f,p,v.head,m,st)
            f=spacer(f,p,v.head)
    for k in range(1,4):
        W=((),(((0,(((1,()),(1,())),)*k),)),(((1,(((2,()),(2,())),)),)))
        for y in [((1,()),),((2,()),),((2,(((3,()),(1,())),)),(0,()))]:
            v=W+(y,);u=independent(v,1,2)
            for n in range(4):
                a=bt_step(u,n)
                if y==((1,()),):assert a==bt_step(v,n+1)
                elif len(y)>1:
                    h=bt_step(v,n+1)
                    for j in range(n,-1,-1):h=independent(h,1+3*j,2+3*j)
                    assert a==h[:len(a)]
                else:assert a==independent(bt_step(v,n),1,2)
                st['outer']+=1
    return st
if __name__=='__main__':print(run())
