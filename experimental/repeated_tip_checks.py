"""反向的两个前缀计数和第一个不满的字母界。"""
from collections import Counter
from random import Random
from experimental.fork_neighbor_checks import val
from experimental.fork_rows_cover import o
from experimental.repeated_tip import gr,G,B,run_of_blocks
from low.native_bt import bt_step,_prefix,_word

def bb(d,n,r,p=0):
    return run_of_blocks(d,p,(r,)*n)

def bound(d,n,r,T,x):
    i=next(j for j in range(n,-1,-1)if T>=bb(d,j,r,x))
    if i==n:assert T==bb(d,n,r,x)
    H=r+1
    rem=T[H*i:]
    assert T[:H*i]==bb(d,i,r,x)
    if not rem or rem[:1]!=bb(d,i+1,r,x)[-H:-r]:return i,H*i,None
    g=x+1+i*H
    un=rem[1:]
    return i,H*i,limits(d,r,x,g,un)
def limits(d,r,p,g,un):
    def post(k):
        return tuple(((g,(d,(((x,B),(p,B)),))),)for x in range(g+1,g+1+k))
    k=next(t for t in range(r,-1,-1)if un>=post(t))
    assert k<r and un[:k]==post(k)
    if k==len(un)or un[k][0][0]<g:return k,0
    f=un[k][0][1]
    assert f[0]<d or f[0]==d and(not f[1]or len(f[1][0])==1 or f[1][0][1][0]<p)
    return k,(1+f[1][0][1][0]if f[0]==d and f[1]and len(f[1][0])>1 else 0)
def phys(f,d,n,r,st,path=(),anc=()):
 start=len(anc)
 stack=list(anc)
 for i,c in enumerate(f):
    x=i+start
    t=next((k for k in range(i+1,len(f))if not f[k]or f[k][0][0]<x),len(f))
    T=f[i+1:t]
    body=bound(d,n,r,T,x)
    stack.append([body,None])
    st['positions']+=1
    W=()
    for u,(p,h) in enumerate(c):
        W=o.add(W,gr.key(h,x))
        G0=val(d,d,p)+(B,)
        assert W<=G0
        st['slots']+=1
        v=x if p>=start else path[p]
        if W==G0:
            assert u+1==len(c)
            bi,skip,prev=stack[p][0]
            if v==p or v>p+skip:
                cur=limits(d,r,p,x,T)
                assert prev is not None and cur<=prev,(p,x,prev,cur)
                stack[-1][1]=[p,cur]
                st['sat']+=1
                if prev[0]>cur[0]:st['less']+=1
        info=stack[p][1]
        if info is not None:
            old,(k,eta)=info
            if p<v<=p+k:
                st['det']+=1
            else:
                assert W<(o.named(eta,d),),(x,p,v,W,eta)
                st['bounded']+=1
                if eta:st['external']+=1
        if h[1]:phys(h[1],d,n,r,st,path[:start]+(x,)*(i+1),stack)
def run(d,N,seed=888):
 rng=Random(seed)
 st=Counter()
 for j in range(N):
    n=rng.randint(1,4)
    r=rng.randint(1,5)
    b=gr.decode(((),)+bb(d,n,r))
    for _ in range(50):
        if not b:break
        f=gr.encode(b,check=False)
        try:phys(f,d,n,r,st)
        except Exception:print('FAIL',d,n,r,o.disp(f)[:630]);raise
        st['tables']+=1
        b=bt_step(b,rng.choice((0,0,1,1,2,2,3)))
        w=len(tuple(_word(b)))
        if w>660:break
        if w>65 or w>8 and rng.random()<.06:b=_prefix(b,rng.randint(1,w-1))
 print(d,st)
if __name__=='__main__':
 import sys
 run(*map(int,sys.argv[1:]))
