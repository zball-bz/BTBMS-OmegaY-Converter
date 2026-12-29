"""把挂在高孩子后的薄森林当作一个不可拆开的标签。见 p_price.md。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from collections import Counter
from random import Random
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step,reachable,show_bt
from experimental import ledge_ceiling as lc,cnf_upper as cn
if __package__:
    from . import v_jump as jump
else:
    import v_jump as jump

I=(1,-1)


@lru_cache(maxsize=49152)
def value(t):return normalize(t)


def raw(d,t):
    if type(d)!=int or d<1:raise ValueError("只处理正次数")
    t=tuple(t)
    if any(t[i+1]>2 and t[i]==1 for i in range(len(t)-1)):
        raise ValueError("只处理薄森林")
    if t and t[0]!=1:raise ValueError("非空森林要从 1 起")
    return (1,2,d+5)+tuple(x+d+7 for x in t)


def low(d,x,p):
    return jump.dm._L(x,d)+jump.dm.I(x)*p


def entry(d,f):
    """给标准 BT 森林 f 返回 D(1+f)，不执行跨侧换算。"""
    from experimental.ledge_v_port import D
    if not f or not any(f):
        # f 是有限数，需要添一个空根。其余无限序数吸收左侧的 1。
        f=((),)+tuple(f)
    return D(d,tuple(f))


def _sum(u,v):
    j=len(u)
    while j and u[j-1]<v:j-=1
    return u[:j]+(v,)


@dataclass
class State:
    y:tuple
    d:int
    bags:dict

    def __post_init__(self):
        a=lc.Chart.read(self.y,self.d)
        self.c=a
        assert set(a.high)==set(self.bags)
        prior={};self.heads=[]
        self.f=[];next_=0
        for x,row in enumerate(a.a):
            if x in a.high:
                p=a.high[x]
                if p in prior:assert value(self.bags[x])<=value(self.bags[prior[p]])
                prior[p]=x
            sheet=[]
            for i,h in enumerate(row):
                if h and h[0][1]==i and a.slots[x][i][0]==i and a.high.get(x)!=i:
                    assert h==w.extend((),i,0)
                    g=prior[i]
                    assert row[g] and g<x
                    sheet.append((i,g))
            self.heads.append(sheet)
            self.f.append(next_)
            if any(row):next_+=1
        self.width=next_
        self.trail=len(self.y)-next((i+1 for i in reversed(range(len(self.y)))if self.y[i]>1),0)

    def header(self,g):
        p=self.c.high[g]
        return 2*self.y[g]-self.y[p]-self.d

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
        v=cls((1,2,d+5),d,{2:tuple(t)})
        assert v.real()==raw(d,t)
        return v

    def move(self,n,*,check=True):
        y=self.y;d=self.d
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


class Chart(jump.Table):
    def __init__(self,s,levels):
        self.s=s;self.c=s.c
        self.levels=levels

    def J(self,i):
        return jump._J(self.s.d,self.levels[value(self.s.bags[i])])

    def steps(self,x,p):
        out=()
        for i,g in self.s.heads[x]:
            if i>p:break
            out=_sum(out,self.J(g))
        return out

    def price(self,x,i,h):
        if not h:return ()
        d=self.s.d;p,l=h[0][1:]
        if not any(self.c.a[p]):
            assert h==w.extend((),p,0)
            return (I,)*(1 if i==p else 2)
        pre=self.steps(x,p)
        if l==d+1:
            assert self.c.high[x]==p==i
            return _sum(pre,self.J(x))
        b,t=self.c.slots[x][p]
        tail=cn.price(h,((),)*(p+1),(d,))
        return pre+(jump._L(d),)*t+tuple((r,self.s.f[v] if r%2 else v)for r,v in tail)

    def covers(self,b):
        if len(b)!=self.s.width:return False
        paths=[jump.column(i,self.s.d,c)for i,c in enumerate(b)]
        for x,c in enumerate(self.c.a):
            for i,h in enumerate(c):
                if not h:continue
                price=self.price(x,i,h)
                t=self.s.f[x]
                while t>self.s.f[i]:
                    t=next((p for v,p in paths[t] if v>=price),-1)
                if t!=self.s.f[i]:
                    raise ArithmeticError((x,i,w.pairs(h),price,show_bt(b),self.s.real()))
        return True


def _cap(b,at,u,d,check):
    x=len(b)-1
    A=jump.column(x,d,b[x])
    j,p=next((i,p)for i,(v,p)in enumerate(A)if v>u)
    prior=A[j-1][0]if j else ()
    k=0
    while k<min(len(prior),len(u)) and prior[k]==u[k]:k+=1
    c=b[x][:j]+tuple((p,jump.letter(x,d,v))for v in u[k:])+((p,()),)
    z=b[:x]+(c,)
    if check:assert reachable(b,z)
    length=len(tuple(jump._word(z)))
    while p>at:
        z=jump._prefix(bt_step(z,1),length)
        p=z[-1][-1][0]
    assert p==at
    return z


def advance(old,new,b,n,typ,*,check=True):
    s=old.s;x=len(s.y)-1
    d=s.d;p=w.bad_root(s.c.a[x])
    f=s.f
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
        u=old.steps(p,p-1)
        for _ in range(n+2):u=_sum(u,new.J(x))
        assert u<old.price(x,p,old.c.a[x][p])
        t=_cap(b,s.f[p],u,d,check)
        z=bt_step(t,2*n+1)
    elif not any(s.c.a[x]):z=b
    elif not n or s.f[p]==s.f[x]:z=b[:-1]
    else:
        if not any(s.c.a[p]):u=()
        else:
            u=max(new.price(x,i,new.c.a[x][i])for i in range(p,x))
            if x in s.c.high:u+= (jump._L(d),)*(n-1)
            if s.f[p]==s.f[p-1]:u=max(u,(I,))
            assert u<old.price(x,p,old.c.a[x][p])
        z=bt_step(_cap(b,s.f[p],u,d,check),n)
    z=z[:new.s.width]
    assert z<b or z==b and s.trail>new.s.trail
    if check:assert bt_standard(z)
    assert new.covers(z)
    return z


def run(d,t,ns,*,check=True):
    states=[State.start(d,t)];types=[]
    for n in ns:
        kind,v=states[-1].move(n)
        states.append(v);types.append(kind)
    levels=sorted({value(t)for s in states for t in s.bags.values()}|{()})
    ranks={k:i for i,k in enumerate(levels)}
    items=[Chart(s,ranks)for s in states]
    b=((),((0,low(d,1,1+ranks[value(tuple(t))])),))
    if check:assert bt_standard(b)
    assert items[0].covers(b)
    for n,typ,u,v in zip(ns,types,items,items[1:]):
        try:b=advance(u,v,b,n,typ,check=check)
        except Exception:
            print("FAIL",d,t,ns,typ,n,u.s.y,u.s.bags,v.s.y,v.s.bags,show_bt(b)[:240],flush=True)
            raise
    return b,states[-1].real(),Counter(types)


def sample(d,N=130):
    rng=Random(d+91432);stats=Counter()
    atlas=((),(1,),(1,1),(1,1,1),(1,2),(1,2,5,1),(1,2,d+9,1),(1,2,d+11,d+11,1),
           (1,2,6,9,11),(1,2,6,9,11,1),(1,2,7,13,1,2,1),(1,2,3,4,5,1),(1,1,2,4,1,1))
    for i in range(N):
        t=rng.choice(atlas)
        if i%4==0:
            t=(1,2,d+9)+tuple(rng.randint(2,d+12)for _ in range(rng.randint(0,4)))+(1,)*rng.randint(0,2)
        ns=[];s=State.start(d,t)
        for j in range(18):
            if not s.y or len(s.real())>24 or s.y[-1]>10**7:break
            n=rng.choice([0,0,0,0,1,1,2,3])
            if j==0 and t and t[-1]==1:n=rng.randint(1,3)
            ns.append(n);_,s=s.move(n)
        b,y,c=run(d,t,ns)
        stats.update(c)
        stats["high_input"]+=any(q>d+5 for q in t)
        stats["paths"]+=1
    return stats


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
