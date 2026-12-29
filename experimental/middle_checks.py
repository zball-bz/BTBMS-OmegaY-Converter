"""逐层、逐切及原位恢复的有限检查。"""
from collections import Counter
from random import Random
from low.native_bt import bt_step,_word,_prefix,show_bt
from full import raw_steps as raw
from full.embedding import bt_standard
from experimental.fork_rows_cover import cn,o
try:from .middle_relay import *
except ImportError:from middle_relay import *


def inspect(b,v,n,out):
 s=v.stop; r=v.copies
 D=v.D
 pre=tuple((k,())for k in v.head)
 cap=pre+(D,)
 def follow(f,i,x,level,z):
    expected_depth=level
    l=0
    for c in f[i+1:]:
        x+=1
        if expected_depth<r:
           exp=v.first(x)
           expected_depth+=1
        else:
           exp=v.V(x,x-1)+(((z,D),)if s else ())
           l+=1;expected_depth=s
        if c!=exp:
           assert c<exp,(v,x,z,c,exp,show_bt(b)[:450])
           if expected_depth==s:l-=1
           break
    return l

 def walk(f,t0,layer):
   stack=list(t0)
   for i,c in enumerate(f):
     x=len(stack)
     P=()
     hits=[]
     for l,(p,h) in enumerate(c):
       P=o.add(P,gr.key(h,x))
       out['slots']+=1
       assert P<=cap
       depth,root,z,ell=stack[p]
       if depth==r:
         V=tuple(gr.key(a,x) for b0,a in v.V(x,p))
         assert P<=V,(x,p,depth,P,V,c)
         out['local']+=1
         if P==V:
           out['atV']+=1
           if l+1<len(c):assert s and c[l+1][0]<=z,(v,x,p,depth,z,c)
           if not s or c[l+1:]==((z,D),):hits.append((l,p))
     root=c[-1][0] if P==cap else -1
     depth=stack[root][0]+1 if root>=0 else 0
     assert depth<=r
     z=root if depth==s else stack[root][2]if depth>s else -1
     ell=follow(f,i,x,depth,z)if depth>=s else None
     if ell is not None:assert ell<=n
     if depth>s:
        assert ell<=stack[root][3]
        out['lift']+=1
        if any(k!=root for k,h in c):out['lift_indirect']+=1
     for l,p in hits:
       assert depth==s and ell<stack[p][3],(x,p,depth,ell,stack[p],show_bt(b))
       out['strict']+=1
       if layer:out['inner']+=1
       if any(k!=p for k,h in c[:l+1]):out['skip']+=1
     stack.append((depth,root,z,ell))
     for k,h in c:
         if h[1]:walk(h[1],stack,layer+1)
 walk(gr.encode(b,check=False),(),0)

def sample(rng):
    d=rng.randrange(5)
    r=rng.randint(1,5)
    s=rng.randrange(r)
    P=tuple(sorted((rng.randint(d+1,d+3)for _ in range(rng.randrange(4))),reverse=True))
    L=tuple(sorted((rng.randint(0,d)for _ in range(rng.randint(1,4))),reverse=True))
    return Middle(P+(d+1,),r,L,s)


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

def ports(v,n=7):
    p0=v.p
    s=v.stop
    d=v.d
    a=raw.step(v.table(),n+2)
    W=v.width
    z=p0+s+W
    q=z+v.copies-s
    g=q+len(v.inner)
    p=p0 if s else z
    def H(p):return one(p,d+1)
    def E(t):return one(p,d) if t==p else w.extend(H(p),t,d)
    Q=(E(q),)+tuple(w.extend(H(p),q+i,k)for i,k in enumerate(v.inner,1))
    R=tuple(z+t*W for t in range(1,n+2))
    assert n>=d+2
    a=a[:R[-1]+1]
    pre=tuple(one(i,e) for i,e in enumerate(v.head))
    for x in R:
        assert a[x][:p0]==pre
        for t in range(p0,p0+s):assert a[x][t]==H(p)
        for t in range(z,q+1):
            assert a[g][t]==H(p) and a[x][t]==E(t)
        for i,J in enumerate(Q[1:]):assert a[x][q+1+i]==J
    down=Counter()
    for t in range(z,q+1):
        b,rights,f=raw.insert(a,R,g,Q[-1])
        c,vr,m=raw.insert(b,rights,t,H(p),f(g))
        for X in (m(t),)+vr:
            assert c[X][:p0]==pre
            for i in range(p0,p0+s):assert c[X][i]>=H(p)
            for i in range(z,q+1):assert c[X][i]>=E(i),(p,i,t,E(i),c[X][i])
            for i in R[:-2]:
               for L in Q[:-1]:
                   assert c[X][i]>=L and raw.Lookup(c).available(i,L)
                   down['static']+=1
            for i,J in enumerate(Q[1:-1]):assert c[X][q+1+i]==J
            assert c[X][g] and c[X][g]<Q[-1]
            down['seams']+=1
        for address in Q:
            degree=w.degree(address)
            for k in range(degree):
                x=R[k]
                address=w.extend(address,x,degree-1-k)
                assert raw.Lookup(a).available(x,address)
                assert a[-1][x]>=address
                for Y in (m(t),)+vr:
                    assert c[Y][x]>=address and raw.Lookup(c).available(x,address)
                    down['dynamic']+=1
        if s or t>z:
            e,L,lift=raw.insert(c,vr,m(t),H(p),m(f(g)))
            x=m(t)
            assert e[lift(x)][x]==E(x)
            assert e[-1][x]>=E(x)
        else:
            y=m(z);Q0=m(q)
            h=H(y)
            e,L,lift=raw.insert(c,vr,Q0,h,m(f(g)))
            e,L,zap=raw.insert(e,L,y,h,lift(Q0))
            assert Q0<zap(y)
            assert e[zap(y)][Q0]==w.extend(h,Q0,d)
            assert e[-1][Q0]>=w.extend(h,Q0,d)
        down['front']+=1
        down['max']=max(down['max'],len(e))
    return down


def transfers(N=180,seed=417):
    states=Counter()
    rng=Random(seed)
    for _ in range(N):
        v=sample(rng)
        z=ports(v)
        states['max']=max(states['max'],z.pop('max'))
        states.update(z)
    return states

def endpoints(D=2,R=3,K=3):
    from experimental.diagonal import Point
    from experimental.relay_rows import Relay
    from itertools import combinations_with_replacement
    out=Counter()
    for d in range(D+1):
      for r in range(1,R+1):
        for head in [(),(d+2,),(d+1,d+1)]:
            levels=head+(d+1,)
            p=Point(levels,r)
            upper=Point(levels,r+1)
            prev=p
            entries=[]
            for n in range(1,K+1):
             for row in combinations_with_replacement(range(d,-1,-1),n):
                if row[-1]:entries.append((row,-1,Relay(levels,r,row,False)))
                for s in range(r+1):
                    entries.append((row,s,Middle(levels,r,row,s)))
            for row,s,v in sorted(entries):
                assert prev.bt()<v.bt()<upper.bt()
                assert prev.y()<v.y()<upper.y()
                a,b=v.y(),v.bt()
                assert w.standard(a) and bt_standard(b)
                if s>=0:
                    assert identify(False,a)==identify(True,b)==v
                    for n in range(3):assert bt_step(b,n)==gr.decode(v.branch(n))
                    if s==r:out['end']+=1
                    else:out['mid']+=1
                else:out['minus']+=1
                for bt,obj in ((False,a),(True,b)):
                    assert adjacent(bt,obj,p)==(v,None)
                    if s>=0:
                        for n in (1,3):
                            c=bt_step(obj,n)if bt else w.step(obj,n)
                            lo,hi=adjacent(bt,c,p)
                            assert lo is None or lo.at(bt)<=c
                            assert hi==v or hi is None and lo.at(bt)==c
                            out['between']+=1
                prev=v
    return out
