from collections import Counter
from random import Random
from .prefix_marks import *
from .mixed_marks_check import sample as base_sample
from low.native_bt import _word,_prefix


def sample(rng,d):
    v=base_sample(rng,d-1)
    p=v.marks[0]+1
    prefix=tuple(sorted((rng.randint(p,d)for _ in range(rng.randint(1,4))),reverse=True))
    return Tag(prefix,v.marks,v.levels)


def upper(n=400,d=5,seed=671):
    rng=Random(seed)
    count=Counter()
    rows=set()
    for i in range(n):
        v=sample(rng,d)
        x=v.y();b=v.bt()
        assert wy.standard(x)and bt_standard(b)
        assert read(x)==read(b,True)==v.canonical()
        rows.add((x,b))
        j=rng.randrange(3)
        t=State.start(v,j)
        path=[j]
        for _ in range(35):
            if not t.y or len(t.y)>36 or len(tuple(_word(t.b)))>350:break
            if len(t.b)==len(t.y):count['same']+=1
            j=rng.choice([0,0,0,1,1,1,2,3])
            if j>1 and len(t.y)>15:j=1
            if j and t.y[-1]>1:
                if t.lanes[-1] is None:count['release']+=1
                else:count['ordinary']+=1
            path.append(j)
            try:t=t.step(j)
            except Exception:
                print(v,path,t,flush=True)
                raise
            count['steps']+=1
            if t.y and rng.random()<.2:
                j=rng.randint(1,len(t.y));t=t.take(j);path.append(-j)
    rows=sorted(rows)
    for x,y in zip(rows,rows[1:]):
        assert x[0]<y[0] and x[1]<y[1],(x,y)
    count['distinct']=len(rows)
    print(count,flush=True)


def audit(b,z,cap,n,c):
    D,P=z.marks,z.prefix
    r=len(D)
    U=tuple((e,False)for e in P)
    def normal(x,p,e):
        return tuple((p,cn.K(x,x)*k)for k in P)+((p,dm._J(x,e)),)
    def walk(f,prior):
        stack=list(prior)
        for i,col in enumerate(f):
            x=len(stack)
            m=0
            while m<r and i+1+m<len(f) and f[i+1+m]==normal(x+1+m,x,D[m]):
                assert i+2+m==len(f)or not f[i+2+m]or f[i+2+m][0][0]<x+m+1
                m+=1
            k=0
            if m<r and i+1+m<len(f):
                g=f[i+1+m]
                j=x+1+m
                if g[:len(P)]==normal(j,x,D[m])[:-1]:
                    for q,h in g[len(P):]:
                        if q!=x or h!=cn.K(j,j)*D[m]:break
                        k+=1
            depth=0
            w=()
            for p,h in col:
                m0,k0,v=stack[p]
                a=0
                while a<len(h)and h[a]==((x,()),(x,())):a+=1
                u=(a,bool(h[a:]))
                while w and w[-1]<u:w=w[:-1]
                w+=(u,)
                c['slots']+=1
                if m0>=x-p>=1 and p+i>=x and col==normal(x,p,D[x-p-1]):continue
                if m0<r:
                    assert w<U+((D[m0],False),)*(k0+1),(x,p,w,m0,k0,col)
                    c['partial']+=1
                else:
                    assert w<=cap
                    c['full']+=1
            if m==r:
                assert w<=cap
                if w==cap and stack[col[-1][0]][0]==r:
                    depth=1+stack[col[-1][0]][2]
                    assert depth<=n
                    c['edge']+=1
            stack.append((m,k,depth))
            for p,h in col:
                if h:walk(h,stack)
            c['positions']+=1
    walk(b,())


def lower(n=600,d=5,seed=151):
    rng=Random(seed)
    c=Counter()
    for _ in range(n):
        z=sample(rng,d)
        v=z.levels
        u=rng.randint(1,4)
        b=bt_step(z.bt(),u)
        e=z.prefix+(v[:-1]+(((v[-1]-1),)*u if v[-1]else ()) if v else ())
        cap=tuple((j,False)for j in e)
        bound=u if v and not v[-1]else 1
        assert bt_standard(b)
        path=[u]
        for _ in range(38):
            if not b:break
            try:audit(b,z,cap,bound,c)
            except Exception:
                print(z,path,show_bt(b)[:1800],flush=True)
                raise
            c['tables']+=1
            i=rng.choice([0,0,0,1,1,1,2,2,3])
            path.append(i);b=bt_step(b,i)
            length=len(tuple(_word(b)))
            if length>970:break
            if length>260 or length>5 and rng.random()<.18:
                i=rng.randrange(length//3,length)
                path.append(-i);b=_prefix(b,i)
    print(dict(c),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
