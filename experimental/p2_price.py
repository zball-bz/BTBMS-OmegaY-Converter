"""共享一个最高标的副本和不透明森林计价。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from types import SimpleNamespace
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step,reachable,show_bt
from experimental import active_cover as ac
from experimental.active_points import Active
from experimental.strong_anchors import K,I
from experimental import cnf_upper as cn
if __package__:
    from . import p_price as first
else:
    import p_price as first
jump=first.jump
value=first.value
_sum=first._sum


def header(d):
    if type(d)!=int or d<0:raise ValueError("需非负次数")
    h=1+(d+2)*(d+3)*(d+7)//6
    return (1,2,d+5,d+5+h)


def raw(d,t):
    v=header(d)
    t=tuple(t)
    if t and t[0]!=1 or any(x==1 and y>2 for x,y in zip(t,t[1:])):raise ValueError("非薄森林")
    z=2*v[-1]-v[-2]-2*d
    return v+tuple(x+z-1 for x in t)


def entry(d,f):
    t=first.entry(d,f)
    return ((),((0,K(1,1)*d+K(1,0)),)+t[-1])


def bound(d):
    top=K(1,1)*d+K(1,0)
    return ((),((0,top),(0,top)))


def critical(d):
    t=raw(d,(1,))
    return t+(t[-1]+2,)


def repeat(d,n):
    if type(n)!=int or n<0:raise ValueError("份数是自然数")
    t=raw(d,(1,))
    for i in range(n):t=raw(d,t)
    return t


def key(d,p):return (2*d+1,p)
def low(d):return (2*d,0)


@dataclass
class State:
    y:tuple
    d:int
    bags:dict

    def __post_init__(self):
        # 零档的用户直接付 H_p，藏起用户后的可见表仍按一对高点读取。
        signature=Active((self.d+1,),1,1) if self.d else SimpleNamespace(levels=(1,),d=0,head=(),copies=1)
        c=ac.Chart(self.y,signature,0)
        self.c=c
        assert set(c.marks)==set(self.bags)
        self.high=c.marks
        self.f=list(c.idx)
        self.width=c.width
        self.trail=len(self.y)-next((i+1 for i in reversed(range(len(self.y)))if self.y[i]>1),0)
        self.heads=[];prior={}
        for x,row in enumerate(c.a):
            if x in self.high:
                p=self.high[x]
                if p in prior:assert value(self.bags[x])<=value(self.bags[prior[p]])
                prior[p]=x
            sheet=[]
            for i,(q,) in ((i,R)for i,R in c.high.items()if len(R)==1 and i<x):
                G=w.extend((),q,self.d+1)
                if row[i]>=w.extend(G,i,0):
                    if c.live(i,x) and self.high.get(x)!=i:
                        assert row[i]==w.extend(G,i,0),(self.y,x,i,row)
                        g=prior[i]
                        assert row[g] and g<x
                        sheet.append((i,g))
            self.heads.append(sheet)

    def header(self,g):
        q=self.high[g]
        return 2*self.y[g]-self.y[q]-2*self.d

    def real(self):
        out=[]
        for i,x in enumerate(self.y):
            out.append(x)
            if i in self.bags:
                u=self.header(i)
                out.extend(t+u-1 for t in self.bags[i])
        return tuple(out)

    @classmethod
    def start(cls,d,t):
        v=cls(header(d),d,{3:tuple(t)})
        assert v.real()==raw(d,t)
        return v

    def move(self,n,*,check=True):
        y,d=self.y,self.d
        x=len(y)-1;bags=self.bags.copy()
        if x<0:raise ValueError("空表")
        t=bags.get(x,())
        if t and t[-1]!=1:
            bags[x]=w.step(t,n,check=False)
            typ="price"
            target=State(y,d,bags)
        elif t:
            bags[x]=t[:-1]
            typ="open" if n else "price"
            g=y+(self.header(x),)
            a=w.cut(g,check=False)[2]
            assert a==self.high[x],(self,a)
            new=w.step(g,n,check=False)
            owner=jump.origin(g,n)
            target=State(new,d,{i:bags[r] for i,r in enumerate(owner)if r in bags})
        else:
            typ="ordinary"
            new=w.step(y,n,check=False)
            owner=jump.origin(y,n)
            target=State(new,d,{i:bags[r] for i,r in enumerate(owner)if r in bags})
        if check:
            z=w.step(self.real(),n,check=False)
            assert z==target.real(),(self,n,z,target,target.real())
        return typ,target


class Chart:
    def __init__(self,s,levels):
        self.s=s;self.c=s.c
        self.levels=levels
        self.d=s.d

    def J(self,i):
        return key(self.d,self.levels[value(self.s.bags[i])])

    def K(self,p):
        return (2*self.d+2,self.s.f[p])

    def steps(self,x,src,p):
        out=()
        for i,g in self.s.heads[x]:
            if i>p:break
            if self.c.high[i][0]==src:out=_sum(out,self.J(g))
        return out

    def seen(self,x,p,j):
        u=self.steps(x,p,j)
        last=next((i for i,g in reversed(self.s.heads[x])if i<=j and self.c.high[i][0]==p),-1)
        t=int(not u)
        G=w.extend((),p,self.d+1)
        for i in range(max(last,p+1),min(j,len(self.c.a[x]))):
            if self.c.a[x][i]==w.extend(G,i,self.d):t+=1
        return (self.K(p),)+u,t

    def ordinary(self,h):
        p=h[0][1]
        return tuple((i,self.s.f[q]if i%2 else q)for i,q in cn.price(h,((),)*(p+1),(self.d,)))

    def price(self,x,i,h):
        if not h:return ()
        d=self.d;p,k=h[0][1:]
        if p==self.c.start[x]:
            assert h==self.c.weak[x]
            return ((1,-1 if d else 0),)*(1 if i==p else 2)
        if k<=d:
            return (self.K(p),)+self.ordinary(h)
        assert k==d+1
        if len(h)>2:
            q=h[1][1]
            u,t=self.seen(x,p,q)
            return u+(low(d),)*t+self.ordinary(h[1:])
        R=self.c.high[x]
        if x in self.c.marks:
            q=self.c.marks[x]
            return (self.K(p),)+_sum(self.steps(q,p,q-1),self.J(x))
        u,t=self.seen(x,p,x)
        if x in self.c.parents:
            g=self.c.parents[x][0]
            return _sum(u,self.J(g))
        return u+(low(d),)*(t+1)

    def covers(self,b):
        assert len(b)==self.s.width
        paths=[column(i,self.s.d,c)for i,c in enumerate(b)]
        for g in self.c.marks:
            b0=self.s.f[self.c.start[g]]
            assert not b[b0] and self.s.f[g]>b0+1
            rate=self.J(g)
            assert any(h and h[:self.d]==K(b0+1,b0+1)*self.d
                       and len(h)>self.d and h[self.d:]==I(b0+1)*(len(h)-self.d)
                       and len(h)-self.d>rate[1] for _,h in b[b0+1])
        for x,c in enumerate(self.c.a):
            for i,h in enumerate(c):
                if not h:continue
                u=self.price(x,i,h)
                t=self.s.f[x]
                while t>self.s.f[i]:
                    t=next((p for v,p in paths[t]if v>=u),-1)
                if t!=self.s.f[i]:
                    raise ArithmeticError((x,i,w.pairs(h),u,self.s.f,self.s.y,show_bt(b)[:550]))
        return True


def column(x,d,c):
    vals=[];out=[]
    for p,h in c:
        if h[:d]==K(x,x)*d and len(h)>d and len(h[d])==2:
            assert len(h)==d+1
            v=(2*d+2,h[d][1][0])
        else:v=jump.column(x,d,((p,h),))[0][0][0]
        while vals and vals[-1]<v:vals.pop()
        vals.append(v);out.append((tuple(vals),p))
    return tuple(out)


def letter(x,d,v):return K(x,x)*d+K(x,v[1]) if v[0]==2*d+2 else jump.letter(x,d,v)


def _cap(b,at,u,d,check):
    x=len(b)-1
    A=column(x,d,b[x])
    j,p=next((i,p)for i,(v,p)in enumerate(A)if v>u)
    prior=A[j-1][0]if j else ()
    k=0
    while k<min(len(prior),len(u)) and prior[k]==u[k]:k+=1
    c=b[x][:j]+tuple((p,letter(x,d,v))for v in u[k:])+((p,()),)
    z=b[:x]+(c,)
    if check:assert reachable(b,z),(show_bt(b),show_bt(z),u)
    length=len(tuple(jump._word(z)))
    while p>at:
        z=jump._prefix(bt_step(z,1),length)
        p=z[-1][-1][0]
    assert p==at
    return z


def advance(old,new,b,n,typ,*,check=True):
    s=old.s;x=len(s.y)-1;f=s.f
    d=s.d;p=w.bad_root(s.c.a[x])
    if typ=="price":
        nxt=f[:]
    elif typ=="open":
        gap=f[x]-f[p]
        nxt=f[:]+[f[i]+2*j*gap for j in range(1,n+1)for i in range(p,x+1)]
    elif not any(s.c.a[x]) or not n:
        nxt=f[:x]
    elif f[p]==f[x]:
        nxt=f[:p]+[-1]*(len(new.s.y)-p)
    else:
        gap=f[x]-f[p]
        nxt=f[:x]+[f[i]+j*gap for j in range(1,n+1)for i in range(p,x)]
    assert len(nxt)==len(new.s.y)
    new.s.f=nxt
    new.s.width=1+max((q for i,q in enumerate(nxt)if new.s.y[i]>1),default=-1)
    if typ=="price":
        u=new.price(x,p,new.c.a[x][p])
        assert u<old.price(x,p,old.c.a[x][p])
        t=_cap(b,s.f[p],u,d,check)
        z=t[:-1]+(t[-1][:-1],)
    elif typ=="open":
        src=s.c.high[p][0]
        u=(old.K(src),)+old.steps(p,src,p-1)
        for _ in range(n+2):u=_sum(u,new.J(x))
        assert u<old.price(x,p,old.c.a[x][p]),(s,n,u)
        t=_cap(b,s.f[p],u,d,check)
        z=bt_step(t,2*n+1)
    elif not any(s.c.a[x]):z=b
    elif not n or s.f[p]==s.f[x]:z=b[:-1]
    else:
        if not any(s.c.a[p]):u=()
        else:
            u=max(new.price(x,i,new.c.a[x][i])for i in range(p,x))
            if x in s.c.marks:u+= (low(d),)*(n-1)
            if s.f[p]==s.f[p-1]:u=max(u,((1,-1 if d else 0),))
            assert u<old.price(x,p,old.c.a[x][p]),(s,n,u,old.price(x,p,old.c.a[x][p]))
        z=bt_step(_cap(b,s.f[p],u,d,check),n)
    z=z[:new.s.width]
    assert z<b or z==b and s.trail>new.s.trail
    if check:assert bt_standard(z)
    assert new.covers(z)
    return z


def run(d,t,n0,ns,*,check=True):
    t=tuple(t)
    if not t or t[-1]!=1:raise ValueError("取一枚末空根作第一支")
    v0=State.start(d,t)
    _,v=v0.move(n0)
    states=[v];types=[]
    for n in ns:
        typ,u=states[-1].move(n)
        states.append(u);types.append(typ)
    levels=sorted({value(x)for s in states for x in s.bags.values()}|{()})
    ranks={k:i for i,k in enumerate(levels)}
    items=[Chart(s,ranks)for s in states]
    q=ranks[value(t[:-1])]
    device=entry(d,((),)*(q+1))
    copies=bt_step(device,n0+2)
    gate=copies[:-1]+(copies[-1][:-1]+((0,()),),)
    b=bt_step(gate,2*n0+2)
    if check:assert bt_standard(b)
    assert items[0].covers(b)
    for i,(n,typ,a,b1)in enumerate(zip(ns,types,items,items[1:])):
        try:b=advance(a,b1,b,n,typ,check=check)
        except Exception:
            print("FAIL",d,t,n0,ns[:i+1],typ,n,a.s.y,a.s.bags,b1.s.y,b1.s.bags,show_bt(b)[:400],flush=True)
            raise
    return b,states[-1].real(),Counter(types)


def sample(d,N=90):
    rng=Random(77231+d);stats=Counter()
    atlas=((1,),(1,1),(1,1,1),(1,2,1),(1,2,5,1),(1,2,d+9,1),(1,2,d+11,d+11,1),
           (1,2,6,9,11,1),(1,2,7,13,1,2,1),(1,2,3,4,5,1),(1,1,2,4,1,1))
    for i in range(N):
        t=rng.choice(atlas)
        n0=rng.choice([0,0,1,1,2,3])
        ns=[];s=State.start(d,t).move(n0)[1]
        for _ in range(15):
            if not s.y or len(s.real())>36 or len(s.y)>23 or s.y[-1]>10**9:break
            n=rng.choice([0,0,0,0,0,1,1,2])
            ns.append(n);typ,s=s.move(n)
        b,y,c=run(d,t,n0,ns,check=i%6==0)
        stats.update(c);stats["paths"]+=1
    return stats


def landmarks(maxd=5,n=6):
    from experimental.strong_crown import crown
    from full import strong as st
    out=Counter()
    for d in range(maxd+1):
        v=critical(d);y=first.normalize(v)
        h=header(d)[-1]-header(d)[-2]
        assert y==(1,d+3,h,h+1)+v[1:] and st.standard(v) and crown(v)==y
        b=bound(d)
        assert bt_standard(b) and w.standard(y)
        plus=raw(d,(1,))[:-1]+(v[-2]+1,)
        assert w.cut(plus,check=False)[-1]==(1 if d else 3) and w.cut(v[:-1],check=False)[-1]==2
        for k in range(n):
            assert w.step(v,k,check=False)==repeat(d,k)
            assert bt_step(b,k+1)==entry(d,bt_step(b,k))
            out["steps"]+=1
    return out


def stress(d,N=100):
    r=Random(3043+d)
    tally=Counter()
    for i in range(N):
        t=r.choice([(1,),(1,1),(1,1,1),(1,2,1),(1,2,d+9,1)])
        n0=r.choice([1,2,3,4])
        ns=[];s=State.start(d,t).move(n0)[1]
        for _ in range(18):
            if len(s.y)<3 or len(s.y)>22 or s.y[-1]>1<<24 or len(s.real())>30:break
            x=len(s.y)-1
            if s.bags.get(x):
                k=r.choice([0,0,1,2])
            else:
                k=r.choice([0,1,1,2,3]) if s.y[x]<5000 else 1
                a=w.bad_root(s.c.a[x])
                if x in s.high:tally["high"]+=1
                elif a in s.high:tally["clone"]+=1
                elif a in s.c.high:tally["user"]+=1
            ns.append(k);kind,s=s.move(k)
            if r.random()<.62:
                target=r.randint(max(2,x-1),x+1)
                while len(s.y)>target:
                    if len(s.y)>70:break
                    ns.append(0);kind,s=s.move(0)
        _,_,stats=run(d,t,n0,ns,check=i%10==0)
        tally.update(stats)
    return tally


def sibling(d,l=2,*,check=True):
    t=(1,1)
    n=1
    s=State.start(d,t).move(n)[1]
    ns=[]
    def take(v):
        nonlocal s
        ns.append(v)
        s=s.move(v)[1]
    take(0);take(0)
    width=len(s.real())
    goal=s.y[3]+1
    while s.y[-1]>goal:
        take(1)
        while len(s.real())>width:take(0)
    assert w.bad_root(s.c.a[-1])==3
    take(1)
    assert s.bags[3]==s.bags[4]==(1,)
    take(l)
    b,y,stats=run(d,t,n,ns,check=check)
    return len(ns),len(b),len(y),stats


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
