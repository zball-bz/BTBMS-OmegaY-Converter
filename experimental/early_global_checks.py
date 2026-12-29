"""局部计价与多层严格复位。真表和两个方向的实际移位。"""
from functools import lru_cache
from collections import Counter
from random import Random
from low.native_bt import _word,_prefix,show_bt,bt_step
from experimental.m_open import add
try:
    from .early_global import *
    from .global_fork_checks import branch
except ImportError:
    from early_global import *
    from global_fork_checks import branch


@lru_cache(maxsize=3072)
def template(obj,n,x,tags,d):
    r,s=obj.r,obj.stop
    seq=branch(obj,n)[d+1:]
    return gr._move(seq,lambda a:tags[a]if a<d else a+x-d)


@lru_cache(maxsize=12032)
def bound(obj,path,tags):
    v=obj.v;k=len(path)-1
    col=branch(obj,1)[obj.r+k+1]
    anchor=obj.r+len(path)
    sub=lambda n:(1,n-anchor)if n>=anchor else (0,path[n-obj.r]if n>=obj.r else tags[n])
    cut=next((i for i,(b,h)in enumerate(col)if b!=anchor-1),len(col))
    row=tuple((sub(b)[1],(d,gr._move(body,sub)))for b,(d,body)in col)
    return tuple(H for b,H in row[:cut]),row[cut:]


def inspect(f,obj,n,stats):
    full=tuple((i,())for i in obj.levels)
    r=obj.r;v=obj.v;s=obj.stop
    def walk(f,pre,layer):
        state=list(pre)
        for i,c in enumerate(f):
            x=len(state)
            after=next((b for b in range(i+1,len(f))if not f[b]or f[b][0][0]<x),len(f))
            T=f[i+1:after]
            W=()
            paths=[]
            hits=[]
            for j,(p,h) in enumerate(c):
                W=add(W,gr.key(h,x))
                assert W<=full
                stats['slots']+=1
                for q in state[p][2]:
                    tags=state[q[0]][4]
                    cap,t=bound(obj,q,tags)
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
            root=c[-1][0]if W==full else -1
            d=1+state[root][0]if root>=0 else 0
            assert d<=r
            chain=(state[root][4]+(root,))if d else ()
            ell=-1
            z=root if d==s else state[root][1] if d>s else -1
            if d>=s:
                T0=template(obj,n,x,chain,d)
                assert T<=T0,(obj,x,n,d,z,T,T0)
                ell=0
                width=obj.step_width
                stop=r-d+v.m+1
                while ell<n and T[:stop]==T0[:stop]and len(T)>=stop:
                    ell+=1;stop+=width
                if d==r:paths.append((x,))
                elif root>=0 and d>s:assert ell<=state[root][3]
                if root>=0 and d>s:
                    assert ell<=state[root][3]
                    stats['higher']+=1
            for p in hits:
                assert d==s and z==state[p][1] and ell<state[p][3]
                stats['reset']+=1
            state.append((d,z,paths,ell,chain))
            stats['nodes']+=1
            for _,h in c:
                if h[1]:walk(h[1],state,layer+1)
    walk(f,(),0)


def run(D=2,L=2,M=3,N=370,cycles=30,seed=2517):
    stats=Counter();rng=Random(seed)
    for _ in range(N):
       obj=sample(rng,d=D,r=4,repeat=M)
       if obj.selfpaid and rng.randrange(2):
           obj=Foreign(obj.levels,obj.r,obj.mu,obj.k,obj.s,1,(w.degree(obj.mu),)*rng.randint(1,3))
           stats["wide"]+=1
       stats['rows']+=1
       for n in range(3):
           b=gr.decode(branch(obj,n))
           for j in range(cycles):
               if not b:break
               try:inspect(gr.encode(b,check=False),obj,n,stats)
               except:
                   print(obj,n,j,show_bt(b)[:750],flush=True);raise
               stats['tables']+=1
               b=bt_step(b,rng.choice((0,0,1,1,2,3)))
               k=len(tuple(_word(b)))
               if k>1300:break
               if k>215 or (k>12 and rng.random()<.1):b=_prefix(b,rng.randint(1,k-1))
    return stats


if __name__=='__main__':print(run())




def phases(v,p,q):
    J=()
    a=-1;d=v.d;t=d+1
    h=w.moved(v.mu,0,p)
    # p 是本组完整链第一号，可能不等于其后被引用的号。
    if p+v.r!=q:h=w.moved(h,p+v.s,q-p-v.r)
    for i,(_,x,k) in enumerate(h[:-1]):
       if x==q+1:
          R=plus(J,q,t-1) if a<q else plus(J[:-2]+(w.END,) if len(J)>2 else (),q,t-1)
          if a<q:yield J,t-1,q
          if t>1:yield R,t-1,None
          yield h,k,None
          return
       if i and a<p:raise AssertionError('missing early position')
       if k<t:yield J,t-1,x
       if i+2==len(h) and k:yield h,k,None
       J=plus(J,x,k);a=x;t=k


def ports(v,st):
    n=9+v.d
    a=raw.step(v.table(),n)
    q=v.q+v.width
    z=v.p+v.s+v.width
    p=z if not v.s else v.p
    origin=v.p
    if v.s and not v.p:
        off=len(a)-1-p
        a=raw.cap(a,p,plus((),p,v.d+1),1)
        p+=off;q+=off;z+=off;origin+=off
    H=plus((),p,v.d+1)
    R=tuple(z+j*v.width for j in range(1,n))
    a=a[:R[-1]+1]
    cap=a[-1][q+1]
    assert cap<plus(H,q,0)
    ps=list(phases(v,p,q))
    assert len(ps)==len(v.fee),(v,ps)
    for (J,k,x),(t,r)in zip(ps,v.fee):
        assert k==t
        if x is not None:
            assert x==(p+r if r<v.s else z+r-v.s)
            if not J or J==H:
                st['ordinary']+=1
                continue
            assert a[-1][x]>=J
            B=plus(J,R[0],k)
            assert raw.Lookup(a).available(R[0],B)
            b,_,f=raw.insert(a,R,x,a[-1][x])
            assert R[0]<f(x) and b[f(x)][R[0]]>=B
            st['honor']+=1
            continue
        h=J
        for i in range(k):
            h=plus(h,R[i],k-1-i)
            assert raw.Lookup(a).available(R[i],h) and h<cap and a[-1][R[i]]>=h
        st['late']+=1
    for x in range(q+1,q+v.m+1):
        b,S,f=raw.insert(a,R,x,cap)
        t,T,g=raw.insert(b,S,q,H,f(x))
        assert t[-1][q]>=plus(H,q,v.d)
        assert t[-1][x]>()
        for y in (g(q),)+T:
            assert all(t[y][i]>=a[-1][i]for i in range(origin,q))
            assert all(t[y][i]>=cap for i in range(q+1,x))
            for J,k,r0 in ps:
                if r0 is not None:continue
                h=J
                for i in range(k):
                    h=plus(h,R[i],k-1-i)
                    assert t[y][R[i]]>=h
                    st['active']+=1
        st['transfer']+=1


def shifts(N=520,seed=144):
    rng=Random(seed);st=Counter()
    for i in range(N):
        x=sample(rng,d=4,r=4,repeat=4)
        try:ports(x,st)
        except:print(x);raise
    return st
