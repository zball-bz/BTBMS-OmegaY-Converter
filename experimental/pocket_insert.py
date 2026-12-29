"""真实材料挂接和留一个备用位置的插入。见 pocket_insert.md。

本文件核对有序性、真支、选列阈值和在两份展开中的嵌入。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from full import weak_y as w
from full.normal_y import normalize
from full.ordinal_y import is_thin
from .chain_fair import _all_profiles, _shift
from .ledge_v_port import _match, _lower, _run
from .p_price import raw
from .ridge_port import _fire


def one(q,d=0):
    return w.extend((),q,d)


L=one(0)
NU=one(1)


def local(a,q,k=0):
    h=a[q+1][q]
    if w.root(h)==q:return one(q,k)
    # d=0 时没有 (p,1)(q,1)，前驱 (p,1)(q,0) 上方就是 (p,1)。
    if k==w.degree(h)==1:return h
    return w.extend(h,q,k)


def private(y,q,d,t):
    """物理位置 q 之后确有规定的 g 和完整的 T。"""
    g=q+1
    end=g+1+len(t)
    a=w.encode(y[:end],check=False)
    h=a[g][q]
    p=w.root(h)
    assert p<=q and a[g]==a[q]+(one(p,d+1),)
    before=a[q] if p==q or d==0 else a[q][:p]+(one(p,d),)+a[q][p+1:]
    u=2*y[g]-y[q]-d*(1+(p!=q))
    assert y[g+1:end]==tuple(v+u-1 for v in t)
    for i,v in enumerate(t,g+1):
        if v==1:
            root=i
            assert a[i]==before+(local(a,q,1),L)+((),)*(i-g-1)
        else:
            assert a[i][:root+1]==tuple(L if h else () for h in a[root])+(L,)
    return u


def lower(t,path):
    for n in path:
        assert t
        t=w.step(t,n,check=False)
    if not t or t[-1]!=1:raise ValueError("降支脚本没有抵达末根")
    return t[:-1]


def insert(y,q,d,t,path,through,*,audit=False):
    """旧材料 T 降到 U+1，在完整的 Q(q,T) 前插入一份 Q(q,U)。"""
    g=q+1
    cut=g+1+len(t)
    assert cut<=through+1<len(y)
    a=w.encode(y,check=False)
    assert a[-1][g]
    u=private(y,q,d,t)
    z=lower(t,path)
    if audit:
        temp=y[:cut]
        f=t
        for n in path:
            temp=w.step(temp,n,check=False)
            f=w.step(f,n,check=False)
            assert temp==y[:g+1]+tuple(v+u-1 for v in f)
    ctl=y[:g+1]+tuple(v+u-1 for v in z+(1,))
    lead=w.step(ctl,1,check=False)[:len(ctl)]
    assert lead==ctl[:-1]+(u-1,)
    v=len(ctl)-1
    shift=v-q
    table=list(w.encode(lead,check=False))
    assert table[v]==a[q]+(local(a,q),L)+((),)*len(z)
    _,p=_all_profiles(tuple(table))
    for c in a[g:through+1]:
        table.append(w._copy(p,table,c,q,shift))
    table=tuple(table)
    new=w.decode(table,check=True)
    private(new,q,d,z)
    private(new,v,d,t)
    if audit:
        witness(y,q,t,z,d,through,table)
    return new,z


def witness(y,q,t,z,d,through,small):
    """式 (2) 的辅助表可以无序，所以逐列按表公式搭 W[1]，不用数字反读它。"""
    g=q+1
    u=private(y,q,d,t)
    ctl=y[:g+1]+tuple(v+u-1 for v in z+(1,))
    c=w.encode(w.step(y,1,check=False),check=False)
    k=len(c)
    a=w.encode(ctl,check=False)
    assert c[:g]==a[:g]
    big=list(c)
    for col in a[g:]:
        big.append(col[:g]+((),)*(k-g)+tuple(w.moved(h,g,k-g) for h in col[g:]))
    assert w.bad_root(big[-1])==q and big[-1][q]==local(a,q,1)
    end=len(big)-1
    _,profiles=_all_profiles(a)
    gap=(local(a,q),)+((),)*(k-g)+(L,)+((),)*len(z)
    big[-1]=big[q]+gap
    for col in c[g:through+1]:
        b=w.moved(col[q],q,end-q)
        lo=min(local(a,q),profiles[q].floor(b))
        mid=(lo,)+((),)*(k-g)+((L if b else ()),)+((),)*len(z)
        big.append(col[:q]+mid+tuple(w.moved(h,q,end-q) for h in col[q:]))
    f=tuple(range(g))+tuple(range(k,len(big)))
    assert len(small)==len(f)
    for x,col in enumerate(small):
        for i,h in enumerate(col):
            assert _shift(h,f)<=big[f[x]][f[i]],(i,x,h,f)


def pair_insert(es,q):
    """在略去私段的辅助表上作同一笔插入。"""
    _,p=_all_profiles(es)
    out=list(es[:q+2])+[es[q]+(local(es,q),L)]
    for c in es[q+1:]:
        out.append(w._copy(p,out,c,q,2))
    _all_profiles(tuple(out))
    return tuple(out)


@dataclass
class Replay:
    d:int
    es:tuple
    y:tuple
    f:tuple
    bags:dict
    marker:int
    rail:tuple

    @classmethod
    def start(cls,d,t,m=4):
        assert d>=1 and m>=3 and is_thin(t)
        y=_run(raw(d,t+(1,)),m)
        f=(0,)+tuple(1+j+(j//2)*len(t) for j in range(2*m+1))
        y=y[:f[-1]+1]+(y[f[-1]]+2,)
        es=w.encode(_run(raw(d,(1,)),m)[:-1],check=False)
        bags={1+2*j:t for j in range(m)}
        r=cls(d,es,y,f,bags,2*m-1,())
        r.check()
        return r

    @classmethod
    def shared(cls,d,t,m=4):
        from .p2_price import raw as shared_raw
        assert d>=0 and m>=3 and is_thin(t)
        y=_run(shared_raw(d,t+(1,)),m)
        f=(0,1)+tuple(2+j+(j//2)*len(t) for j in range(2*m+1))
        y=y[:f[-1]+1]+(y[f[-1]]+2,)
        es=w.encode(_run(shared_raw(d,(1,)),m)[:-1],check=False)
        bags={2+2*j:t for j in range(m)}
        r=cls(d,es,y,f,bags,2*m,())
        r.check()
        return r

    def plain(self):
        return tuple(i for i in range(3,len(self.f)-1)
                        if i not in self.bags and i-1 not in self.bags)

    def check(self):
        _match(self.es,self.y,self.f)
        a=w.encode(self.y,check=False)
        for q,t in self.bags.items():
            assert self.f[q]+1==self.f[q+1]
            assert self.f[q]+1+len(t)<self.f[q+2]
            private(self.y,self.f[q],self.d,t)
        for i in self.plain():
            j=self.f[i]
            assert a[j+1][j]>=NU
            assert all(c[i]>=NU for c in self.es[i+1:-1])
        assert self.es[-1][self.marker]>=NU
        for j in self.rail or (len(self.y)-1,):
            assert all(a[j][i] for i in self.f)
        if not self.rail:
            assert self.f[-1]==len(self.y)-2
            assert self.y[-1]==self.y[-2]+2

    def allocate(self,n):
        assert not self.rail
        x=len(self.y)-1
        width=x-w.cut(self.y,check=False)[2]
        self.rail=tuple(x+i*width for i in range(n+1))
        self.y=_run(self.y,n+1)[:self.rail[-1]+1]
        self.check()

    def add(self,q,path):
        assert len(self.rail)>=2 and q in self.bags and q>1
        y,z=insert(self.y,self.f[q],self.d,self.bags[q],path,self.rail[-2],audit=True)
        delta=len(z)+2
        self.y=y
        self.f=self.f[:q+2]+tuple(i+delta for i in self.f[q:])
        self.rail=tuple(i+delta for i in self.rail[:-1])
        self.bags={i+2*(i>=q):t for i,t in self.bags.items()}
        self.bags[q]=z
        self.es=pair_insert(self.es,q)
        self.marker+=2*(self.marker>=q)
        self.check()

    def fire(self,c,u=None,h=None):
        assert len(self.rail)>=2
        if u is None:
            assert c in self.bags and c>1
            u=c+1
            h=self.es[u][c]
        elif (u in self.bags or u in self.plain()) and h==one(c,self.d+1):
            assert c<u and self.es[u][c]==h
        else:
            assert c in self.plain() and u in self.plain() and c<u and h>NU
        y=_lower(self.y,self.f[c],self.f[u],_shift(h,self.f))
        delta=self.rail[-1]-self.f[c]
        self.rail=tuple(i+delta for i in self.rail[:-1])
        self.y=_run(y,1)[:self.rail[-1]+1]
        self.f=self.f[:u]+tuple(i+delta for i in self.f[c:])
        self.bags={i:t for i,t in self.bags.items() if i+1<u}|{
            i+u-c:t for i,t in self.bags.items() if i>=c}
        self.es=_fire(self.es,c,u,h)
        self.marker+=(u-c)*(self.marker>=c)
        self.check()

    def close(self,target):
        assert len(self.rail)==1 and target in self.plain() and target<self.marker
        u=len(self.es)-1
        y=_lower(self.y,self.f[self.marker],self.f[u],NU)
        x=len(y)-1
        y=_run(y,1)[:x+2]
        self.es=_fire(self.es,self.marker,u,NU)[:u+1]
        self.f=self.f[:u]+(x,)
        assert y[-1]>=y[-2]+2
        self.y=y[:-1]+(y[-2]+2,)
        self.rail=()
        self.marker=target
        self.check()


def test(samples=32, seed=779):
    rng=Random(seed)
    counter=Counter()
    for d in range(1,4):
        for t,path in [
            ((1,),()),((1,2),(2,)),((1,2,1),()),((1,2,7,8),(0,0,3)),
            ((1,2,d+5,d+8,d+10),(1,0,0,0,0,0,2)),
            ((1,2,4,5,1,2),(1,)),
        ]:
            p=Replay.start(d,t,m=3)
            p.allocate(1)
            p.add(3,path)
            counter["private_steps"]+=len(path)
            counter["smaller"]+=1
            assert p.bags[5]==t
        for _ in range(samples):
            t=rng.choice([(1,1),(1,2),(1,2,4),(1,2,1),(1,1,1),(1,2,4,4)])
            p=Replay.start(d,t,m=3)
            p.allocate(4)
            p.fire(3)
            p.fire(6)
            if rng.randrange(2):
                p.fire(3,6,one(3,rng.randrange(d+1)))
                bags=[q for q,b in p.bags.items() if q>1]
                q=rng.choice(bags)
                before=False
            else:
                q=4
                before=True
            path=(0,)*rng.randrange(len(t))
            while t[len(t)-1-len(path)]!=1:path+=(0,)
            p.add(q,path)
            if before:p.fire(3,8,one(3,rng.randrange(d+1)))
            assert 3 in p.plain()
            p.close(3)
            counter["full"]+=1
            counter["smaller"]+=1
            counter["ordinary"]+=3
            counter["marked"]+=1
            counter["longest"]=max(counter["longest"],len(p.y))
        print("degree",d,counter,flush=True)
    u=(1,2,6,9,8)
    v=(1,2,6,8,14,19,18)
    assert normalize(u)<normalize(v)
    return counter


if __name__=="__main__":
    import sys
    test(*map(int,sys.argv[1:]))
