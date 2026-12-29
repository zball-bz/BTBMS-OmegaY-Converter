from random import Random
from collections import Counter
from low.native_bt import _word,_prefix
from .mixed_marks import *


def sample(rng,d):
    cap=rng.randrange(d+1)
    t=tuple(sorted([rng.randint(cap,d) for _ in range(rng.randrange(5))]+[cap],reverse=True))
    e=tuple(sorted([rng.randint(0,cap) for _ in range(rng.randrange(5))],reverse=True))
    return Tag(t,e)


def upper(n=600,d=4,seed=726):
    rng=Random(seed)
    c=Counter()
    seen=set()
    for _ in range(n):
        z=sample(rng,d)
        for bt in (False,True):
            assert read(z.at(bt),bt)==z.canonical()
            assert translate(z.at(bt),bt)==z.at(not bt)
        seen.add((z.y(),z.bt()))
        i=rng.randrange(4)
        s=State.start(z,i)
        path=[i]
        for j in range(32):
            if len(s.y)>32 or not s.y or len(tuple(_word(s.b)))>240:break
            i=rng.choice([0,0,0,1,1,1,2,3])
            if len(s.y)>15 and i>1:i=1
            if s.lanes[-1]is None and i:
                c["release"]+=1
                if s.limits[-1]>s.limits[wy.cut(s.y)[2]]:c["raise"]+=1
            elif i and s.y[-1]>1:c["ordinary"]+=1
            path.append(i)
            try:s=s.step(i)
            except Exception:
                print(z,path,s,flush=True)
                raise
            c['steps']+=1
            if s.y and rng.random()<.22:
                i=rng.randint(1,len(s.y));s=s.take(i);path.append(-i)
    rows=sorted(seen)
    assert all(x[1]<y[1] for x,y in zip(rows,rows[1:]))
    c["anchors"]=len(rows)
    print(dict(c),flush=True)


def audit(b,z,cap,n,c):
    D=z.marks
    r=len(D)
    def walk(f,prior):
        stack=list(prior)
        for i,col in enumerate(f):
            x=len(stack)
            m=0
            while m<r and i+1+m<len(f)and f[i+1+m]==((x,dm._J(x+m+1,D[m])),):
                assert i+2+m==len(f)or not f[i+2+m]or f[i+2+m][0][0]<x+m+1
                m+=1
            k=0
            if m<r and i+1+m<len(f):
                for q,h in f[i+1+m]:
                    if q!=x or h!=cn.K(x+1+m,x+1+m)*D[m]:break
                    k+=1
            depth=0
            word=()
            for p,h in col:
                m0,k0,v,is_leaf=stack[p]
                rel=0
                while rel<len(h) and h[rel]==((x,()),(x,())):rel+=1
                a=(rel,bool(h[rel:]))
                while word and word[-1]<a:word=word[:-1]
                word+=(a,)
                c['slots']+=1
                if len(col)==1 and m0>=x-p>=1 and p+i>=x and col[0][1]==dm._J(x,D[x-p-1]):
                    assert not m
                    continue
                if m0<r:
                    e=D[m0]
                    if e==0 and is_leaf and not m0:
                        assert len(col)==1 and not h
                        continue
                    assert word<((e,False),)*(k0+1),(x,p,word,m0,k0,col)
                    c['partial']+=1
                else:
                    assert word<=cap
                    c['full']+=1
            if m==r:
                assert word<=cap
                if word==cap and stack[col[-1][0]][0]==r:
                    depth=1+stack[col[-1][0]][2]
                    assert depth<=n
                    c['edge']+=1
            elif m>0 and D[m]==0:
                assert all(not b for _,b in col)
            is_leaf=len(col)==1 and col[0][1]==dm._J(x,0)
            stack.append((m,k,depth,is_leaf))
            for p,h in col:
                if h:walk(h,stack)
            c['positions']+=1
    walk(b,())


def lower(n=600,d=5,seed=803):
    rng=Random(seed)
    c=Counter()
    for _ in range(n):
        z=sample(rng,d)
        v=z.levels
        if not v or not v[0]and len(v)<=2:continue
        u=rng.randint(1,5)
        b=bt_step(z.bt(),u)
        e=v[:-1]+(((v[-1]-1),)*(u+int(len(v)==1)) if v[-1]else ())
        cap=tuple((j,False)for j in e)
        bound=u if not v[-1]else 1
        assert bt_standard(b)
        path=[u]
        for _ in range(42):
            if not b:break
            try:audit(b,z,cap,bound,c)
            except Exception:
                print(z,path,show_bt(b)[:1500],flush=True)
                raise
            c['tables']+=1
            i=rng.choice([0,0,0,1,1,1,2,2,3])
            path.append(i);b=bt_step(b,i)
            length=len(tuple(_word(b)))
            if length>800:break
            if length>220 or length>5 and rng.random()<.2:
                i=rng.randrange(length//3,length)
                path.append(-i);b=_prefix(b,i)
    print(dict(c),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
