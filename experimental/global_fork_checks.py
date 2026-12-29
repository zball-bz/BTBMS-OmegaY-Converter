"""全额后真正付满，区分非末级同名段和最终外部恢复。"""
from collections import Counter
from random import Random
from functools import lru_cache
from low.native_bt import _word,_prefix,show_bt,bt_step
from experimental.m_open import add,named
try:from .global_fork import *
except ImportError:from global_fork import *


@lru_cache(maxsize=1024)
def branch(obj,n):return gr.step(obj.form(),n)


@lru_cache(maxsize=32768)
def template(obj,n,x,z):
    r=obj.r
    t=branch(obj,n)[r+1:]
    return gr._move(t,lambda a:z if a==r-1 else a+x-r)


@lru_cache(maxsize=8192)
def bound(obj,path,z):
    v=obj.v;k=len(path)-1
    col=branch(obj,1)[obj.r+k+1]
    anchor=obj.r+len(path)
    sub=lambda n:(1,n-anchor) if n>=anchor else (0,path[n-obj.r] if n>=obj.r else z)
    cut=next((i for i,(b,h) in enumerate(col)if b!=anchor-1),len(col))
    row=tuple((sub(b)[1],(d,gr._move(body,sub)))for b,(d,body)in col)
    return tuple(H for b,H in row[:cut]),row[cut:]


def inspect(f,obj,n,stats):
    full=tuple((i,())for i in obj.levels)
    r=obj.r;v=obj.v
    def walk(f,pre,layer):
        state=list(pre)
        for i,c in enumerate(f):
            x=len(state)
            after=next((b for b in range(i+1,len(f))if not f[b] or f[b][0][0]<x),len(f))
            T=f[i+1:after]
            W=()
            paths=[]
            hits=[]
            for j,(p,h) in enumerate(c):
                W=add(W,gr.key(h,x))
                assert W<=full
                stats['slots']+=1
                for q in state[p][2]:
                    z=state[q[0]][1]
                    cap,t=bound(obj,q,z)
                    assert W<=cap,(v.label(),p,x,q,W,cap)
                    if W==cap:
                        S=tuple((m,gr.key(u,x))for m,u in c[j+1:])
                        assert S<=t,(v.label(),p,x,q,S,t)
                        stats['exact']+=1
                        if layer:stats['inner']+=1
                        if c[0][0]!=p:stats['cross']+=1
                        if S==t:
                            if len(q)<=v.m:paths.append(q+(x,))
                            else:hits.append(q[0])
                        if len(q)==1:assert not S
            z=c[-1][0]if W==full else -1
            depth=1+state[z][0]if z>=0 else 0
            assert depth<=r
            ell=-1
            if depth==r:
                assert T<=template(obj,n,x,z),(obj,x,n,T,template(obj,n,x,z))
                ell=0
                j=0
                while j<len(T):
                    whole=template(obj,1,x+j,z)[:v.m+1]
                    if T[j:j+v.m+1]!=whole:break
                    j+=v.m+1
                    ell+=1
                assert ell<=n
                paths.append((x,))
            for p in hits:
                assert depth==r and z==state[p][1] and ell<state[p][3]
                stats['reset']+=1
            state.append((depth,z,paths,ell))
            stats['nodes']+=1
            for _,h in c:
                if h[1]:walk(h[1],state,layer+1)
    walk(f,(),0)


def run(D=2,L=2,M=3,N=450,cycles=30,seed=991):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for obj in source:
       v=obj.v
       if obj.local.case!='plus'or v.top and v.m==1:continue
       if stats['rows']>=N:break
       stats['rows']+=1
       for n in range(3):
           b=gr.decode(branch(obj,n))
           for j in range(cycles):
               if not b:break
               try:inspect(gr.encode(b,check=False),obj,n,stats)
               except:
                   print(obj,n,j,show_bt(b)[:900],flush=True);raise
               stats['tables']+=1
               b=bt_step(b,rng.choice((0,0,1,1,2,3)))
               k=len(tuple(_word(b)))
               if k>1300:break
               if k>215 or (k>12 and rng.random()<.1):b=_prefix(b,rng.randint(1,k-1))
    return stats

if __name__=='__main__':print(run())


@lru_cache(maxsize=4096)
def body_max(obj,n,path,stop=None):
    s=len(path)-1
    if stop is not None:s=stop
    r=obj.r
    col=branch(obj,n)[r+s+1:]
    return gr._move(col,lambda t:path[t-r]if t<r+s else path[-1]+t-r-s)


@lru_cache(maxsize=8192)
def body_bound(obj,n,path):
    c=body_max(obj,n,path)[0]
    count=next((i for i,(p,h)in enumerate(c)if p!=path[-1]),len(c))
    row=tuple((p,gr.key(h,path[-1]+1))for p,h in c)
    return tuple(h for r,h in row[:count]),row[count:]


def body_inspect(f,obj,n,stats):
    C=tuple((k,())for k in obj.levels)
    r=obj.r;v=obj.v;c0=obj.local.c
    def walk(f,pre,layer):
        stack=list(pre)
        for i,c in enumerate(f):
            x=len(stack)
            end=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
            T=f[i+1:end]
            W=()
            links=[]
            for a,(p,h)in enumerate(c):
                W=add(W,gr.key(h,x));assert W<=C
                stats['slots']+=1
                for z,b in stack[p][2]:
                    s=len(z)-1
                    if s==v.m and b==0:
                        assert W<=(gr.BARE,)*2
                        stats['empty']+=1
                        continue
                    H,u=body_bound(obj,b,z)
                    assert W<=H,(obj,x,p,s,z,W,H,c)
                    if W==H:
                        t=tuple((p0,gr.key(h0,x))for p0,h0 in c[a+1:])
                        assert t<=u,(obj,x,p,s,z,t,u)
                        if s==0:assert not t
                        stats['equal']+=1
                        if layer:stats['inner']+=1
                        if p!=c[0][0]:stats['cross']+=1
                        if t!=u:continue
                        if s+1<c0:
                            k=z+(x,)
                            assert T<=body_max(obj,b,k)
                            links.append((k,b))
                        elif s+1==c0:
                            k=z+(x,)
                            y=next((j for j in range(b+1)if T<=body_max(obj,j,k)),None)
                            assert y is not None
                            links.append((k,y))
                        elif s<v.m:
                            k=z+(x,)
                            assert T<=body_max(obj,b,k)
                            links.append((k,b))
                        else:
                            k=z[:c0]+(x,)
                            assert T<=body_max(obj,b-1,k)
                            links.append((k,b-1));stats['drop']+=1
            z=c[-1][0]if W==C else -1
            depth=stack[z][0]+1 if z>=0 else 0
            assert depth<=r
            if depth==r:
                assert T<=body_max(obj,n,(x,))
                links.append(((x,),n))
            stack.append((depth,z,links))
            for p,h in c:
                if h[1]:walk(h[1],stack,layer+1)
    walk(f,(),0)


def run_body(D=2,L=2,M=3,N=350,cycles=25,seed=1991):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for obj in source:
       if obj.local.case!='body':continue
       if stats['rows']>=N:break
       stats['rows']+=1
       for n in range(3):
           b=gr.decode(branch(obj,n))
           for j in range(cycles):
               if not b:break
               try:body_inspect(gr.encode(b,check=False),obj,n,stats)
               except:
                   print(obj,n,j,show_bt(b)[:850],flush=True);raise
               stats['tables']+=1
               b=bt_step(b,rng.choice((0,0,1,1,2,3)))
               k=len(tuple(_word(b)))
               if k>1200:break
               if k>180 or (k>12 and rng.random()<.1):b=_prefix(b,rng.randint(1,k-1))
    return stats


def cofinal(D=2,L=2,M=3):
    stats=Counter()
    for obj in entries(D,L,M):
        t=obj.local
        if t.case not in ('rise','copy'):continue
        for n in range(1,5):
            a=raw.step(obj.table(),n)
            y=w.decode(a)
            p=obj.p
            z=tuple(tuple(back(h,obj.d,obj.q,p)for h in c[obj.q:])for c in a[obj.q:])
            yt,bt=t.active(n)
            assert w.encode(yt)==z
            f=((),)+tuple(((i,obj.D),)for i in range(obj.r))+gr._move(gr.encode(bt)[1:],lambda a:a+obj.r)
            b=fp.at_bt(f,obj.head)
            assert bt_standard(gr.decode(b))and w.standard(y)
            if t.case=='rise':
                assert branch(obj,n)<=b<branch(obj,n+3)
            else:
                assert b in (branch(obj,n),branch(obj,n+1))
            stats[t.case]+=1
    return stats
