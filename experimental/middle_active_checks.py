"""活动根与较低档次串中，逐层监测最后实际支付和转移支撑。"""
from collections import Counter
from random import Random
from full import raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import _word,_prefix,show_bt,bt_step
try:
 from .middle_active import *
 from .middle_checks import inspect
except ImportError:
 from middle_active import *
 from middle_checks import inspect


def sample(rng):
    d=rng.randint(1,4)
    r=rng.randint(1,4)
    k=rng.randint(1,d)
    s=rng.randrange(r)
    P=tuple(sorted((rng.randint(d+1,d+3)for _ in range(rng.randrange(3))),reverse=True))
    L=tuple(sorted((rng.randint(0,k)for _ in range(rng.randint(0,4))),reverse=True)) if k<d else ()
    return Joint(P+(d+1,),r,k,L,s)


def ports(v,n=7):
    p0=v.p;s=v.stop
    d=v.d
    a=raw.step(v.table(),n+2)
    W=v.width
    z=p0+s+W
    q=z+v.copies-s
    h=q+1
    g=h+len(v.inner)
    p=p0 if s else z
    H=one(p,d+1)
    def E(t):return one(p,d) if t==p else w.extend(H,t,d)
    U=w.extend(H,q,v.grade+1)if v.grade<d else H
    Q=(w.extend(H,q,v.grade),)+tuple(w.extend(U,h+i,k)for i,k in enumerate(v.inner,1))
    R=tuple(z+t*W for t in range(1,n+2))
    a=a[:R[-1]+1]
    pre=(one(0,0),)+tuple(one(i,e) for i,e in enumerate(v.head,1))
    for x in R:
        assert a[x][:p0]==pre
        for t in range(p0,p0+s):assert a[x][t]==H
        for t in range(z,q):
            assert a[q][t]==H and a[x][t]==E(t)
        assert a[x][q]==Q[0] and a[h][q]==H
        assert a[x][h]==one(0,0)
        for i,J in enumerate(Q[1:]):assert a[x][h+1+i]==J
    down=Counter()
    for t in range(z,q+1):
        if v.inner:
            b,R1,f=raw.insert(a,R,g,Q[-1])
            c,R2,m=raw.insert(b,R1,q,U,f(g))
        else:
            c,R2,m=raw.insert(a,R,q,Q[0])
        if t<q:
            y,Q3,w0=raw.insert(c,R2,t,H,m(q))
            q2=w0(m(q));h2=w0(m(h));T=w0(t)
        else:
            y,Q3=c,R2
            q2=m(q);h2=m(h);T=q2
        for X in (T,)+Q3:
            assert y[X][:p0]==pre
            for i in range(p0,p0+s):assert y[X][i]>=H
            for i in range(z,q):assert y[X][i]>=E(i)
            assert y[X][q]>=w.extend(H,q,v.grade-int(not v.inner))
            assert y[X][h]>=one(0,0)
            for i in R[:-2]:
               for L in Q[:-1]:
                  assert y[X][i]>=L and raw.Lookup(y).available(i,L)
                  down['static']+=1
            for i,J in enumerate(Q[1:-1]):assert y[X][h+1+i]==J
            if v.inner:assert y[X][g] and y[X][g]<Q[-1]
            down['seams']+=1
        for address in Q:
            degree=w.degree(address)
            for k in range(degree):
                x=R[k]
                address=w.extend(address,x,degree-1-k)
                assert raw.Lookup(a).available(x,address)
                assert a[-1][x]>=address
                for Y in (T,)+Q3:
                    assert y[Y][x]>=address and raw.Lookup(y).available(x,address)
                    down['dynamic']+=1
        if s or t>z:
            ref=q2 if t<q else h2
            e,L,lift=raw.insert(y,Q3,T,H,ref)
            assert e[lift(T)][T]==E(T)
            assert e[-1][T]>=E(T)
        else:
            H1=one(T,d+1)
            e,L,lift=raw.insert(y,Q3,q2,H1,h2)
            e,L,zap=raw.insert(e,L,T,H1,lift(q2))
            assert q2<zap(T)
            assert e[zap(T)][q2]==w.extend(H1,q2,d)
            assert e[-1][q2]>=w.extend(H1,q2,d)
        down['front']+=1
        down['max']=max(down['max'],len(e))
    return down


def transfers(N=120,seed=622):
    states=Counter()
    rng=Random(seed)
    for _ in range(N):
        v=sample(rng)
        try:z=ports(v)
        except:
            print(v);raise
        states['max']=max(states['max'],z.pop('max'))
        states.update(z)
    return states
def audit(N=500,seed=277):
 rng=Random(seed);out=Counter()
 for _ in range(N):
    v=sample(rng)
    n=rng.randint(1,5)
    b=v.bt()
    assert bt_standard(b)
    assert v==identify(True,b)==identify(False,v.y())
    b=bt_step(b,n)
    assert b==gr.decode(v.branch(n))
    for t in range(38):
       if not b:break
       try:inspect(b,v,n,out)
       except:print(v,n,t,show_bt(b)[:800]);raise
       out['states']+=1
       b=bt_step(b,rng.choice((0,0,1,1,2,3)))
       L=len(tuple(_word(b)))
       if L>1800:break
       if L>320 or (L>8 and rng.random()<.075): b=_prefix(b,rng.randrange(1,L))
 return out

if __name__=='__main__':print(audit())


def endpoints(D=3,R=3,K=3):
    from experimental.diagonal import Point
    from experimental.subrelay import Cascade,Crest
    from itertools import combinations_with_replacement
    from full.normal_y import normalize
    out=Counter()
    for d in range(1,D+1):
      for r in range(1,R+1):
        for head in [(),(d+1,)]:
            L=head+(d+1,)
            p=Point(L,r)
            upper=Point(L,r+1)
            prev=p
            entries=[]
            for k in range(1,d+1):
               for s in range(r):entries.append(Joint(L,r,k,(),s))
               entries.append(Active(L,r,k))
               if k==d:continue
               rows=sorted(row for n in range(1,K+1)for row in combinations_with_replacement(range(k,-1,-1),n))
               for row in rows:
                 if row[-1]:entries.append(Cascade(L,r,k,row,False))
                 for s in range(r):entries.append(Joint(L,r,k,row,s))
                 entries.append(Cascade(L,r,k,row))
               entries.append(Crest(L,r,k))
            for v in entries:
               a,b=v.y(),v.bt()
               assert prev.bt()<b<upper.bt() and prev.y()<a<upper.y(),(v,prev,a)
               assert w.standard(a)and bt_standard(b)
               for bt,x in ((False,a),(True,b)):
                    assert adjacent(bt,x,p)==(v,None)
                    if isinstance(v,Joint):
                        assert identify(bt,x)==v
                        y=bt_step(x,1)if bt else w.step(x,1)
                        t,g=adjacent(bt,y,p)
                        assert (t is None or t.at(bt)<=y) and (g is None or g.at(bt)==x)
                        out['inside']+=1
               if isinstance(v,Joint):
                   out['extra'if v.inner else 'base']+=1
                   if len(a)<=12:
                       assert normalize(v.raw(),shortcuts=False)==a
                       out['norm']+=1
               else:out['allied']+=1
               prev=v
    return out
