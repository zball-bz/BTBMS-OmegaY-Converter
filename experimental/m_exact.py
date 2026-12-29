"""Z 的所有原生分支，以及相应的 BT 价格逐层包入。"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from random import Random
from full import grades as bt, weak_y as w
from full.embedding import bt_standard
from full.strong import standard
from low.native_bt import show_bt, reachable, bt_step
from experimental import m_open as op, m_scale as sc, strong_crown
from experimental.m_tariff import bound as family
bare=bt.BARE


def row(d,k,x,p,r=None):
    """返回同父段的高度词。r=None 为极限，r 为其第 r 支。"""
    if not k:
        k0=(d,(((x,bare),(p,bare)),))
        j0=(d,(((x,bare),),))
        return (k0,(d,j0[1]*2)) if r is None else (k0,)+(j0,)*r
    prev=row(d,k-1,x+1,p,r)
    return ((d,(((x,bare),)+tuple((p,h)for h in prev),)),)


def _params(d,k):
    if type(d)!=int or d<0 or type(k)!=int or k<0:raise ValueError("次数和支号应为自然数")


def actual(d,k,r=None):
    _params(d,k)
    return bt.decode(((),tuple((0,t) for t in row(d,k,1,0,r))))


def raw(d,k):
    _params(d,k)
    return w.step(sc.raw(d),k,check=False)


def ypoint(d,k):
    _params(d,k)
    return w.step(sc.standard(d),k,check=True)


def locate_y(y):
    y=tuple(y)
    if len(y)<8 or y[0]!=1:return None
    d=y[1]-3
    if d<0 or y[:8]!=sc.standard(d)[:8] or (len(y)-8)%3:return None
    k=(len(y)-8)//3
    return (d,k) if y==ypoint(d,k) else None


def locate_b(b):
    if len(b)!=2 or b[0] or not b[1]:return None
    try:two=bt.encode(b,check=False)[1]
    except (ValueError,IndexError,TypeError):return None
    d=two[0][1][0]
    k=0
    while len(two)==1:
        h=two[0][1]
        if h[0]!=d or len(h[1])!=1:return None
        two=h[1][0][1:]
        k+=1
    return (d,k) if b==actual(d,k) else None


def to_bt(y):
    z=locate_y(y)
    return None if z is None else actual(*z)


def to_y(b):
    z=locate_b(b)
    return None if z is None else ypoint(*z)


def setup(d,N,l):
    """第 N 组按 l 释放以后用的较低覆盖。"""
    _params(d,N)
    if type(l)!=int or l<0:raise ValueError("l 应非负")
    r=l+1
    def D(t,k):return row(d,k,t,1,r+k)
    def g2(t,k):
        assert k
        root=t+1
        T=(((t,bare),)+tuple((1,h)for h in D(root,k-1)),)
        if k==1:
            T+=tuple(tuple((x-1,h)for h in D(x,0)) for x in range(t+2,t+2+2*(l+1)))
        else:
            T+=( ((root,D(t+2,k-1)[0]),)*2,
                 ((t+2,D(t+3,k-1)[0]),(t+2,g2(t+3,k-1))))
        return (d,T)
    if N:B=((),((0,row(d,N,1,0,r+N)[0]),),((1,D(2,N)[0]),),((2,D(3,N)[0]),(2,g2(3,N))))
    z=w.step(raw(d,N),l,check=False)
    if not N:
        B=((),)+tuple(tuple((x-1,h)for h in row(d,0,x,x-1,r))for x in range(1,len(z)))
    f=tuple(range(len(z)))
    levels=(0,0)+tuple(k for k in reversed(range(1,N+1))for j in range(3))+(0,)*(2*l+2)
    return Cover(z,d,B,f,levels,r)


@dataclass
class Cover(op.Cover):
    r:int=1

    def bound(self,p,k):
        x=self.f[p]+1
        return tuple(op.key(x,h)for h in row(self.d,k,x,self.f[p],self.r+k))

    def D(self,p,x):
        return self.bound(p,self.levels[x])[0]

    def J(self,g):
        if self.levels[g]:return super().J(g)
        return self.bound(self.S.src[g],0)[1]

    def price(self,x,i,h,s=None):
        if s is None:s=self.S
        if h and len(h)==2 and h[0][2]==self.d+1 and (x in s.marks or x in s.owners):
            return self.bound(s.src[x],self.levels[x])
        return super().price(x,i,h,s)

    def check(self,cert=False):
        f,s=self.f,self.S
        assert len(self.levels)==len(self.y)
        for x,p in s.src.items():
            for q,r in s.src.items():
                if p==r and q<x and s.a[x][q]>=op.channel(self.d,p,q,0):
                    assert self.levels[q]==self.levels[x], (self.y,q,x,p,self.levels)
            for g in s.path[x]:
                if s.src[g]==p:
                    assert self.levels[x]<self.levels[g],(self.y,x,g,self.levels)
        for g,q in self.S.marks.items():
            if not self.levels[g]:
                assert g not in s.groups
                continue
            c=self.col(g)
            p=s.src[g];x=f[g];a=f[q];k=self.levels[g]
            assert c[0]==(a,op.unkey(x,self.D(p,g))) and c[1][0]==a
            if g not in s.groups:assert self.J(g)==self.K(p)
            else:
                Z=self.J(g)
                assert self.bound(p,k-1)[0]<Z<self.bound(p,k)[0]
        for t,g in s.t.items():
            c=self.col(t)
            p=s.src[g];x=f[t];k=self.levels[g]
            assert c==((f[g],bare),)+tuple((f[p],op.unkey(x,h))for h in self.bound(p,k-1)),(t,g,c)
        for q,gs in s.owners.items():
            fees=[self.J(g)for g in gs]
            assert fees==sorted(fees,reverse=True)
        for x,C in enumerate(s.a):
            count=Counter(p for q,p,g in s.duties[x]if g is not None and self.levels[g]==0)
            assert max(count.values(),default=0)<self.r
            paths=self.trace(x)
            if any(C) and x not in s.t:assert self.col(x)[0][1]!=bare,(x,self.y,self.col(x))
            for i,h in enumerate(C):
                if not h:continue
                P=self.price(x,i,h)
                assert s.path[x][:len(s.path[i])]==s.path[i]
                z=f[x]
                while z>f[i]:z=next((u for v,u in paths[z]if v>=P),-1)
                if z!=f[i]:
                    print('bad',x,i,h,P,self.y,self.f,op.disp(self.B)[:420])
                    raise ArithmeticError('missing BT path')
        if cert:assert bt_standard(bt.decode(self.B)),op.disp(self.B)[:420]
        return self

    def move(self,n,check=False):
        f,s,d=self.f,self.S,self.d
        x=len(f)-1
        assert x>=0
        y=w.step(self.y,n,check=False)
        c=w.bad_root(s.a[x])
        cap=None
        if x in s.t:
            g=s.t[x]
            assert c==s.marks[g] and self.levels[g]>0
            q=f[c];z=f[g];p=s.src[g]
            prev=self.col(g)[1][1][1][:f[x]-z-1]
            J=(d,prev) if prev else op.unkey(z,self.K(p))
            cut=self.col(g)[:1]+((q,J),)
            if n:
                cap=self.cut(g,cut+((q,bare),))
                new=bt.step(cap,n*2+1)
                gap=z-q
                f2=f[:x]+tuple(f[i]+2*j*gap for j in range(1,n+1)for i in range(c,x))
                typ="user"
            else:
                new=self.cut(g,cut)
                f2=f[:x];typ="user0"
        elif c<0 or not n:
            f2=f[:x]
            new=self.cut(x-1)if x else ()
            typ="drop"
        else:
            s2=op.Y(y,d)
            X=f[x];a=f[c];gap=X-a
            f2=f[:x]+tuple(f[i]+j*gap for j in range(1,n+1)for i in range(c,x))
            if x in s.marks and self.levels[x]:
                cap=self.cut(x,self.col(x)[:1]+((a,bare),))
                typ="mark"
            else:
                W=max((self.price(x,i,s2.a[x][i],s2)for i in range(c,x)),default=())
                if x in s.marks:W+=((d,()),)*(n-1)
                if s.a[x][c]!=w.extend((),s.roots[x],0):W=max(W,(op.token,))
                assert W<self.price(x,c,s.a[x][c]),(x,c,s.a[x][c],W,self.price(x,c,s.a[x][c]),self.y)
                cap=self.cap(x,W,a)
                typ="pay"
                if s.path[x]!=s.path[c]:typ="cross"
                elif c in s.marks:typ="clone"
                elif c in s.t:typ="fork"
                elif x in s.marks:typ="leaf"
                if any(h[0]==d and h[1] and len(h[1][0])>1 and h[1][0][1][1]!=bare for h in W):typ+="J"
            new=bt.step(cap,n)
        assert new<self.B
        if check and cap:
            assert bt_standard(bt.decode(cap)), ("bad cap",typ,op.disp(cap)[:620],self.y,n)
            assert reachable(bt.decode(self.B),bt.decode(cap))
        lvl=self.levels[:x]+(self.levels[c:x]*n if c>=0 else ())
        z=Cover(y,d,new,f2,lvl,self.r)
        if c>=0 and n:z=Cover(y,d,z.cut(len(y)-1),f2,lvl,self.r)
        return z.check(check),typ


def points(D=3,N=4,L=4):
    count=Counter()
    for d in range(D+1):
        for k in range(N+1):
            y=raw(d,k);b=actual(d,k)
            assert standard(y) and strong_crown.crown(y)==ypoint(d,k)
            assert bt_standard(b) and to_y(b)==ypoint(d,k) and to_bt(to_y(b))==b
            a=k+int(d==0)
            assert bt_step(sc.mark(d),a)<b<bt_step(sc.mark(d),a+1)
            count["terms"]+=1
            for l in range(L+1):
                assert bt_step(b,l)==actual(d,k,l)
                count["branches"]+=1
                z=setup(d,k,l).check(True)
                assert bt.decode(z.B)<actual(d,k,k+l+2)
                count["diagrams"]+=1
    return count

def sample(d=1,N=80,nmax=3,seed=1669):
    r=Random(seed+23*d)
    stats=Counter()
    for i in range(N):
        k=r.randint(0,nmax);l=r.randint(0,3)
        z=setup(d,k,l).check(i%15==0)
        hist=[]
        for j in range(30):
            if not z.y or len(z.y)>50:break
            n=0 if len(z.y)>24 or z.y[-1]>2**26 else r.choice((0,0,0,0,1,1,2))
            hist.append(n)
            try:z,kind=z.move(n,check=i%15==0)
            except Exception:
                print("fail",d,k,l,i,hist,z.y,z.f,z.levels,op.disp(z.B)[:420],flush=True)
                raise
            stats[kind]+=1
            stats["depth"]=max(stats["depth"],max(map(len,z.S.path),default=0))
    return stats


def force(d=1,N=1,l=1,copies=2,opening=2):
    if N<=0:raise ValueError("需要至少一层未开的用户")
    z=setup(d,N,l).check(True)
    stats=Counter()
    t=4+3*(N-1)
    def take(n,cert=False):
        nonlocal z
        z,kind=z.move(n,check=cert)
        stats[kind]+=1
    while len(z.y)>t+3:take(0)
    while z.y[-1]>z.y[t]+1:
        width=len(z.y)
        take(1)
        while len(z.y)>width:take(0)
    assert w.bad_root(z.S.a[-1])==t
    take(copies,True)
    take(0)
    assert len(z.S.groups[t-1])==copies+1
    take(opening,True)
    while len(z.y)>t+2*copies+1:take(0)
    take(1,True)
    assert stats["payJ"]+stats["crossJ"]
    return stats


def fees(d,N,r):
    return tuple(bt.key(t,1)for t in row(d,N,1,0,r))


def check_slots(z,d,N,r,stats,start=0):
    for x,col in enumerate(z,start):
        Q=()
        for p,h in col:
            Q=op.add(Q,bt.key(h,x))
            lim=tuple(bt.key(t,x)for t in row(d,N,x,p,r))
            assert Q<=lim,(d,N,r,Q,lim,p,x,op.disp(z)[:500])
            stats["slots"]+=1
            if start:stats["inner"]+=1
            if Q==lim:stats["equal"]+=1
            if h[1]:check_slots(h[1],d,N,r,stats,x+1)
    return stats


def verify(D=3,K=3,S=6,repeats=15,seed=419):
    from low.native_bt import _prefix,_word
    rng=Random(seed)
    stats=Counter()
    for d in range(D+1):
        for n in range(K+1):
            for r in range(S+1):
                b=actual(d,n,r)
                for _ in range(repeats):
                    z=b
                    for i in range(15):
                        if not z:break
                        check_slots(bt.encode(z,check=False),d,n,r,stats)
                        stats['tables']+=1
                        t=bt_step(z,rng.choice((0,0,0,1,1,2,3)))
                        size=len(tuple(_word(t)))
                        if size>900:break
                        if size>150 or size>5 and rng.random()<.16:t=_prefix(t,rng.randint(2,size-1))
                        z=t
    return stats


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
