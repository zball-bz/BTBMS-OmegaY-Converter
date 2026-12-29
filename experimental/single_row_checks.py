"""非增单对的物理栈、逐支上界与每个定义址的移低。"""
from collections import Counter
from random import Random
from functools import lru_cache

from experimental.low_fork_lower import insert
from experimental.fork_rows_cover import write
from experimental import m_open as op, cnf_upper as cn
from full import grades as gr, weak_y as w

from low.native_bt import bt_step,_word,_prefix
try:
    from experimental.single_rows import OneList,points,bare,addr
except ModuleNotFoundError:
    from single_rows import OneList,points,bare,addr


def cost(d,h,p):
    return (op.named(p,d),)+(((h,()),)if h else ())


@lru_cache(maxsize=2048)
def bound(v,n,p):
    return gr._move(v.code(n)[1:],lambda k:k+p)


def term_key(f,x):
    return gr._move(f,lambda k:(0,k)if k<x else (1,k-x))


def physical(v,n,f,count,stack=()):
    start=len(stack)
    stack=list(stack)
    d,m=v.d,v.m
    for off,c in enumerate(f):
        x=off+start
        end=next((t for t in range(off+1,len(f))if not f[t] or f[t][0][0]<x),len(f))
        body=f[off+1:end]
        assert body<=bound(v,n,x)
        l=0
        while True:
            r=v.rows(x+l*(m+1))
            if body[l*(m+1):(l+1)*(m+1)]!=r[:-1]+(r[-1][:-1],):
                break
            l+=1
        assert l<=n
        key=term_key(body,x)
        node=[l,key,[]]
        stack.append(node)
        price=()
        count['positions']+=1
        for i,(p,h)in enumerate(c):
            price=op.add(price,gr.key(h,x))
            C=cost(d,d,p)+(bare,)
            assert price<=C
            count['slots']+=1
            if start:count['inner']+=1
            if price==C:
                assert i+1==len(c)
                node[2].append((p,x))
                count['full']+=1
            for chain in stack[p][2]:
                j=len(chain)-1
                q=chain[0]
                E=cost(d,v.hs[j-1],q)
                assert price<=E,(v,n,x,p,chain,price,E)
                if price<E:continue
                tail=c[i+1:]
                r=d if j<m else v.r
                req=tuple((chain[k],b) for k,b in v.suffix(0,j,r))
                if j<m:req+=((q,bare),)
                assert tail<=req,(v,n,c,i,tail,req,chain)
                count['ties']+=1
                if c[0][0]!=p: count['switched']+=1
                if tail==req:
                    if j<m:
                        node[2].append(chain+(x,))
                        count['chain']+=1
                    else:
                        assert l<stack[q][0],(v,c,i,body,x,chain)
                        count['strict']+=1
                if j>=2 and v.hs[j-2]>v.hs[j-1]:
                    count['jumps']+=1
            if h[1]:
                physical(v,n,h[1],count,stack)


def physical_search(D=2,M=3,runs=2,seed=33449):
    rng=Random(seed)
    out=Counter()
    for v in points(D,M):
        out['points']+=1
        for n in range(4):
            for _ in range(runs):
                b=gr.decode(v.code(n))
                for _ in range(35):
                    if not b:break
                    physical(v,n,gr.encode(b,check=False),out)
                    b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                    size=len(tuple(_word(b)))
                    out['terms']+=1
                    if size>1300:break
                    if size>=140 or size>9 and rng.random()<.12:
                        b=_prefix(b,rng.randint(1,size-1))
    return dict(out)


def price(v,h):
    if not h:return ()
    p,e=h[0][1:]
    z=(op.named(p,v.d),)
    if e==0:return z
    if e==v.d+1:
        assert len(h)==2
        return cost(v.d,v.d,p)+(bare,)
    b=min(k for k in (*v.hs,v.r,v.d) if k>=e)
    return z+tuple((s//2,())if s%2==0 else op.named(t,s//2)
                   for s,t in cn.price(h,((),)*(p+1),(b,)))


def verify(v,y,f,stat):
    a=w.encode(y,check=False)
    assert len(a)==len(f)
    nodes=[]
    for x,c in enumerate(f):
        assert not c or c[0][1]!=bare
        z=()
        row=[]
        for p,h in c:
            z=op.add(z,gr.key(h,x))
            row.append((p,z))
        nodes.append(row)
        for p,h in enumerate(a[x]):
            if not h:continue
            W=price(v,h)
            j=x
            while j>p:j=next((q for q,t in nodes[j]if t>=W),-1)
            assert j==p,(v,y,x,p,h,W,f)
            stat['fees']+=1
    return a


def upper(D=2,M=3,runs=3,seed=673):
    rng=Random(seed)
    stat=Counter()
    for v in points(D,M):
        for j in range(1,4):
            base=w.step(v.y(),j)
            for m in range(runs):
                y=base
                f=v.code(j)
                for turn in range(32):
                    if not y:break
                    a=verify(v,y,f,stat)
                    x=len(y)-1
                    n=0 if len(y)>15 else rng.choice((0,0,1,2))
                    root=w.bad_root(a[-1])
                    y=w.step(y,n,check=False)
                    stat['steps']+=1
                    if not n or root<0:
                        f=f[:-1]
                        continue
                    b=w.encode(y,check=False)
                    Q=max(price(v,t)for t in b[x][root:])
                    assert Q<price(v,a[x][root])
                    f=write(f,root,Q,n,m==0 and turn<3)
                    if m==0 and turn<3:
                        stat['genuine']+=1
    return dict(stat)


def transport(D=1,M=3):
    stat=Counter()
    for v in points(D,M):
        p=v.m+1
        y=w.step(v.y(),6)[:6*p+1]
        right=tuple(range(2*p,len(y),p))
        g=tuple(p+j for j in range(1,v.m+1))
        for s,c in enumerate(g):
            a,r,f=insert(y,right,c,addr(p,v.hs[s]))
            b,t,m=insert(a,r,p,addr(p,v.d+1),f(c))
            tab=w.encode(b,check=False)
            root=m(f(p))
            assert all(tab[u][p]>=addr(p,v.d)for u in (root,)+t)
            assert all(tab[u][c] for u in t)
            for j,g0 in enumerate(g[:s]):
                e=addr(p,v.hs[j])
                assert all(tab[u][g0]==e for u in (root,)+t)
                stat['fixed']+=1
                if v.hs[j]>v.hs[s]:stat['higher']+=1
            for j,g0 in enumerate(g):
                k=m(f(g0))
                assert tab[k][root]==addr(root,v.d+1)
                assert all(tab[u][k]>=addr(root,v.hs[j])for u in t)
            stat['scripts']+=1
    return dict(stat)


if __name__=='__main__':
    print(transport())
    print(physical_search(3,3,2))
    print(upper())
