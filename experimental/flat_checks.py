from random import Random
from itertools import combinations_with_replacement
from collections import Counter
from .flat_cover import *
from .flat_cover import _word
from low.native_bt import _prefix


def wanted(rows,s,m,d):
    return [tuple(sorted([rows.choice(range(d+1))for _ in range(rows.randint(1,m))],reverse=True))for _ in range(rows.randint(1,s))]


def instances(rng,s,m,d):
    while True:
        t=Flat(tuple(sorted(wanted(rng,s,m,d),reverse=True)))
        a=[()]
        emit(a,0,(),t.rows)
        if len(a)<=30:return t


def upper(n=300,d=3,seed=829):
    rng=Random(seed);c=Counter()
    rows=set()
    for j in range(n):
        t=instances(rng,5,4,d)
        a=State.start(t)
        assert read(a.y)==read(a.b,True)==t
        rows.add((a.y,a.b))
        path=[]
        for _ in range(42):
            if not a.y or len(a.y)>36 or len(tuple(_word(a.b)))>500:break
            q=a.units[-1]
            if q.rows:
                c['opened']+=1
                w=q.rows[-1]
                k=fissure(q.base,w)
                if k<len(q.base):c['up']+=1
                if k<len(w)-1:c['num']+=1
            else:c['plain']+=1
            i=rng.choice([0,0,0,0,1,1,2,3])
            if len(a.y)>15 and i>1:i=1
            path.append(i)
            try:a=a.step(i)
            except Exception:
                print('failed',t,path,flush=True);print(a,flush=True);raise
    rows=sorted(rows)
    for x,z in zip(rows,rows[1:]):
        assert x[0]<z[0]and x[1]<z[1],(x,z)
    c['distinct']=len(rows)
    print(dict(c),flush=True)


def audit(b,S,N,result):
    M=len(S)-1
    def walk(f,prior):
        stack=list(prior);start=len(prior)
        for j,col in enumerate(f):
            x=len(stack)
            def count(p):
                m=0
                while m<M:
                    t=p+1+m
                    if t-start>=len(f)or f[t-start]!=terminal(S[m],p,t):break
                    assert t+1-start>=len(f)or not f[t+1-start]or f[t+1-start][0][0]<t
                    m+=1
                return m
            m=count(x)
            w=S[m]
            u=w[:-1]
            v=0
            k=j+m+1
            if w[-1]>0:
                if k<len(f):
                    seq=f[k];y=k+start
                    if seq[:len(u)]==tuple((x,cn.K(y,y)*l)for l in u):
                        for p,h in seq[len(u):]:
                            if p!=x or h!=cn.K(y,y)*(w[-1]-1):break
                            v+=1
            else:
                q=x
                while k<len(f):
                    y=k+start
                    if f[k]!=tuple((q,cn.K(y,y)*l)for l in u)or count(y)!=m:break
                    v+=1
                    q=y;k+=m+1
            if m==M:assert v<=N+1
            live=(j+1<len(f) and f[j+1] and f[j+1][0][0]==x)
            charge=()
            for p,h in col:
                m0,v0,notempty=stack[p]
                n=0
                while n<len(h)and h[n]==((x,()),(x,())):n+=1
                a=(n,bool(h[n:]))
                while charge and charge[-1]<a:charge=charge[:-1]
                charge+=(a,)
                result['slots']+=1
                if p>=start and 0<x-p<=m0 and col==terminal(S[x-p-1],p,x):continue
                u0=S[m0][:-1];e=S[m0][-1]
                if e:
                    if not u0 and e==1 and len(col)==1 and not h:continue
                    assert charge<tuple((z,False) for z in u0+(e-1,)*(v0+1)),(x,col,p,m0,v0,charge)
                    result['dynamic']+=1
                else:
                    cap=tuple((z,False)for z in u0)
                    assert charge<=cap,(x,col,charge,cap)
                    result['static']+=1
            if not w[-1] and live:assert charge<=tuple((z,False)for z in u)
            if charge and live and not S[m0][-1] and charge==tuple((z,False)for z in S[m0][:-1]):
                assert notempty and (m,v)<(m0,v0),(x,col,m,v,m0,v0)
                result['edge']+=1
            stack.append((m,v,live))
            for _,h in col:
                if h:walk(h,stack)
            result['positions']+=1
    walk(b,())


def lower(n=1800,d=6,seed=109):
    rng=Random(seed);result=Counter()
    for _ in range(n):
        S=tuple(sorted(wanted(rng,7,5,d),reverse=True))
        if S[-1] in ((0,),(0,0)):continue
        j=rng.randint(1,4)
        b=bt_step(Flat(S).bt(),j)
        path=[j]
        for _ in range(38):
            if not b:break
            try:audit(b,S,j,result)
            except Exception:print(S,path,show_bt(b)[:1500],flush=True);raise
            result['tables']+=1
            i=rng.choice([0,0,0,1,1,1,2,2,3])
            path.append(i);b=bt_step(b,i)
            l=len(tuple(_word(b)))
            if l>950:break
            if l>230 or l>5 and rng.random()<.19:
                i=rng.randrange(l//3,l);path.append(-i);b=_prefix(b,i)
    print(result,flush=True)


def syntax(n=3,r=3,d=2):
    words=[]
    for m in range(1,n+1):
        words.extend(v[::-1]for v in combinations_with_replacement(range(d+1),m))
    words.sort()
    rows=[];length=0
    for s in range(1,r+1):
        for seq in combinations_with_replacement(words,s):
            z=Flat(seq[::-1])
            t=z.y()
            b=z.bt()
            assert wy.standard(t)and bt_standard(b)
            assert read(t)==read(b,True)==z
            rows.append((t,b))
            length=max(length,len(t))
    rows.sort()
    assert all(a[0]<b[0]and a[1]<b[1]for a,b in zip(rows,rows[1:]))
    print(dict(anchors=len(rows),length=length),flush=True)


if __name__=='__main__':
    import sys
    globals()[sys.argv[1]](*map(int,sys.argv[2:]))
