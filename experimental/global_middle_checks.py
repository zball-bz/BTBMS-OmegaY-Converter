"""局部计价与多层严格复位。真表和两个方向的实际移位。"""
from functools import lru_cache
from collections import Counter
from random import Random
from low.native_bt import _word,_prefix,show_bt,bt_step
from experimental.m_open import add
try:
    from .global_middle import *
    from .global_fork_checks import branch
except ImportError:
    from global_middle import *
    from global_fork_checks import branch


@lru_cache(maxsize=3072)
def template(obj,n,x,z,d):
    r,s=obj.r,obj.stop
    seq=branch(obj,n)[d+1:]
    return gr._move(seq,lambda a:z if a==s-1 else a+x-d)


@lru_cache(maxsize=12032)
def bound(obj,path,z):
    v=obj.v;k=len(path)-1
    col=branch(obj,1)[obj.r+k+1]
    anchor=obj.r+len(path)
    sub=lambda n:(1,n-anchor)if n>=anchor else (0,path[n-obj.r]if n>=obj.r else z)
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
            root=c[-1][0]if W==full else -1
            d=1+state[root][0]if root>=0 else 0
            assert d<=r
            ell=-1
            z=root if d==s else state[root][1] if d>s else -1
            if d>=s:
                T0=template(obj,n,x,z,d)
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
            state.append((d,z,paths,ell))
            stats['nodes']+=1
            for _,h in c:
                if h[1]:walk(h[1],state,layer+1)
    walk(f,(),0)


def run(D=2,L=2,M=3,N=370,cycles=30,seed=2517):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for parent in source:
       v=parent.v
       if parent.local.case!='plus'or v.top and v.m==1:continue
       if stats['rows']>=N:break
       obj=Shift(parent,rng.randrange(parent.r))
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


def ports(obj,out):
    assert obj.local.case=='plus'
    d=obj.d
    k=obj.b
    s=obj.stop
    W=obj.true_width
    n=8+d
    a=raw.step(obj.table(),n)
    q=obj.q+W
    z=q-obj.span
    p=z if not s else obj.p
    H=plus((),p,d+1)
    R=tuple(z+i*W for i in range(1,n))
    a=a[:R[-1]+1]
    top=plus(H,q,k)
    Q=tuple(local_address(h,d,q,p)for h in obj.v.layout())
    for y in R:
        assert a[y][q]==top
        assert a[y][q+1:q+1+obj.v.width]==Q
        assert all(a[y][i]==H for i in range(obj.p,obj.p+s))
    h=q+1+Q.index(max(Q)) if max(Q)>top else q
    highest=a[-1][h]
    assert highest==max(top,max(Q))
    for t in range(z,q):
        b,L,f=raw.insert(a,R,h,highest)
        c,M,g=raw.insert(b,L,t,H,f(h))
        for Y in (g(t),)+M:
            assert all(c[Y][i]>=H for i in range(obj.p,obj.p+s))
            for i in range(z,q):
                e=plus((),i,d)if i==p else plus(H,i,d)
                assert c[Y][i]>=e
            for t0 in R[:d+1]:
                for fee in (top,)+Q:
                    if fee<highest:
                        assert c[Y][t0]>=fee and raw.Lookup(c).available(t0,fee)
                        out['prior']+=1
            if w.degree(highest):
                t1=highest
                for j in range(w.degree(highest)):
                    x=R[j]
                    t1=plus(t1,x,w.degree(t1)-1)
                    assert c[Y][x]>=t1 and raw.Lookup(c).available(x,t1)
                    out['positive']+=1
        out['phase']+=1
        out['size']=max(out['size'],len(c))
    # 以 q 为工作主点转交提前不满，所有早 t 的常元在两次移动中均固定。
    for h in range(q+1,q+1+obj.v.width):
        b,L,f=raw.insert(a,R,h,a[-1][h])
        c,M,g=raw.insert(b,L,q,H,f(h))
        for Y in (g(q),)+M:
            assert all(c[Y][i]>=a[-1][i]for i in range(obj.p,q))
            assert c[Y][q]>=plus(H,q,d)
            for v0 in range(q+1,h):assert c[Y][v0]>=a[h][v0]
        out['local']+=1


def shifts(D=2,L=2,M=3,N=450,seed=261):
    stats=Counter();rng=Random(seed)
    group=[obj for obj in entries(D,L,M)if obj.local.case=='plus']
    rng.shuffle(group)
    for x in group[:N]:
        u=Shift(x,rng.randrange(x.r))
        try:ports(u,stats)
        except:print(u);raise
    return stats
