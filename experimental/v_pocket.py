"""最高标下有一次本名直接孩子，孩子的全部后裔只以最低行越过它。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import weak_y as wy
from full.normal_y import normalize
from full.embedding import bt_standard
if __package__:
    from . import v_jump as jump
else:
    import v_jump as jump
lc=jump.lc


def point(d):
    if type(d)!=int or d<1:raise ValueError("次数应为正")
    return (1,2,d+5,d+8,d+10)


def initial(d,n):
    if type(n)!=int or n<0:raise ValueError("副本数应是自然数")
    return wy.step(point(d),n,check=False)


def low(a,i):
    while a[i]:
        k=next((p for p,z in enumerate(a[i]) if z),-1)
        if k<0:break
        i=k
    return wy.extend((),i,0)


@lru_cache(maxsize=16384)
def true(t):
    return normalize(t)


def _append(v,a):
    j=len(v)
    while j and v[j-1]<a:j-=1
    return v[:j]+(a,)


@dataclass(frozen=True)
class Chart:
    y:tuple
    d:int
    c:lc.Chart
    blocks:dict
    groups:tuple
    weights:dict

    @classmethod
    def read(cls,y,d,*,normal=True):
        c=lc.Chart.read(y,d)
        a=c.a
        high=c.high
        blocks={g:[] for g in high}
        parents={}
        for g,p in high.items():parents.setdefault(p,[]).append(g)
        groups=[]
        for x,row in enumerate(a):
            roles=[]
            for p in jump._users(c,x):
                g=next(i for i in parents[p] if i<x and row[i])
                roles.append((p,g))
                k=row[p][0][2]
                if not k:continue
                assert k==1
                L=low(a,p)
                assert row==a[p]+(wy.extend((),p,1),)+((),)*(g-p-1)+(L,)+((),)*(x-g-1)
                end=next((j for j in range(x+1,len(y)) if not a[j][x]),len(y))
                assert x==(blocks[g][-1][1] if blocks[g] else g+1)
                for j in range(x+1,end):
                    assert a[j][:x+1]==tuple(L if h else () for h in row)+(L,)
                blocks[g].append((x,end))
            groups.append(tuple(roles))
        weights={}
        if normal:
            for g,es in blocks.items():
                raw=tuple(a-y[x]+1 for x,end in es for a in y[x:end])
                weights[g]=true(raw)
            for gs in parents.values():
                assert all(weights[i]>=weights[j] for i,j in zip(gs,gs[1:]))
        return cls(y,d,c,blocks,tuple(groups),weights)

    def score(self,x,p):
        v=()
        for a,g in self.groups[x]:
            if a>p:break
            v=_append(v,self.weights[g])
        return v

    def all_scores(self):
        return {self.score(x,a)for x,rs in enumerate(self.groups)for a,g in rs}

    def test(self,new,n):
        back=jump.origin(self.y,n)
        assert len(back)==len(new.y)
        root=wy.bad_root(self.c.a[-1])
        for x,rs in enumerate(new.groups):
            delta=x-back[x]
            for p,g in rs:
                if delta and root<=p<root+delta:continue
                assert (back[p],back[g])in self.groups[back[x]]
                assert new.score(x,p)<=self.score(back[x],back[p])
        for g,p in new.c.high.items():
            assert self.c.high[back[g]]==back[p]
            assert new.weights[g]<=self.weights[back[g]],(self.y,new.y,g,new.blocks,self.blocks)
        assert max(new.all_scores(),default=())<=max(self.all_scores(),default=())


class Costs(jump.Table):
    def __init__(self,ch,table):
        self.ch=ch
        self.c=ch.c
        self.table=table
        self.high=len(table)
        self.d=ch.d

    def head(self,x,p):
        q=self.ch.score(x,p)
        return () if not q else (jump._J(self.d,self.table[q]),)

    def price(self,x,h):
        if not h:return ()
        d=self.c.d;p,k=h[0][1:]
        if k==d+1:return (jump._J(d,self.high),)
        _,t=self.c.slots[x][p]
        return self.head(x,p)+(jump._L(d),)*t+jump.cn.price(h,((),)*(p+1),(d,))

    def pay(self,y,n):
        x=len(y)-1
        _,s,a=wy.cut(y,check=False)
        if x not in self.c.high:return max(self.price(x,h) for h in s[a:])
        _,t=self.c.slots[x][a-1]
        if self.c.a[a][a-1]==wy.extend((),a-1,self.d):t+=1
        return self.head(x,a-1)+(jump._L(self.d),)*(n+t)


def run(y,d,ns,*,check=True):
    ys=jump.path(y,ns)
    cs=[Chart.read(z,d)for z in ys]
    levels=sorted({k for c in cs for k in c.all_scores()})
    table={u:i for i,u in enumerate(levels)}
    states=[Costs(c,table)for c in cs]
    high=len(levels)
    b=((),)+tuple(((i-1,jump.letter(i,d,jump._J(d,high))),)for i in range(1,len(y)))
    if check:assert bt_standard(b)
    assert states[0].covers(b)
    for i,n in enumerate(ns):
        cs[i].test(cs[i+1],n)
        z=jump._cover_step(ys[i],b,d,n,states[i],check=check)
        assert z<b and states[i+1].covers(z),(i,ns,ys[i],b,n,ys[i+1],z)
        if check:assert bt_standard(z)
        b=z
    return b,len(levels)


def sample(d,N=200,cap=19):
    from random import Random
    r=Random(4003+d)
    steps=activ=total=0;depth=0
    for _ in range(N):
        y=initial(d,r.randint(1,4))
        t=y;ns=[]
        for k in range(14):
            if len(t)<=2 or len(t)>cap or t[-1]>10**7:break
            n=r.choice([0,0,1,1,2])
            if len(t)>cap//2 and r.random()<.4:n=0
            ns.append(n)
            x=lc.Chart.read(t,d)
            i=len(t)-1
            if n and wy.bad_root(x.a[i]) in jump._users(x,i):activ+=1
            t=wy.step(t,n,check=False)
        try:
            b,l=run(y,d,ns)
        except Exception:
            print("failed",d,y,ns,flush=True)
            raise
        depth=max(depth,l)
        total+=1;steps+=len(ns)
    return total,steps,activ,depth


def marked(d,t):
    """把薄森林 t 的每枚空根换成同一个 g 的一次本名用户。"""
    if d<1:raise ValueError("需要正次数")
    t=tuple(t)
    if any(t[i+1]!=2 for i,q in enumerate(t[:-1])if q==1 and t[i+1]!=1):
        raise ValueError("输入需要是薄表")
    return (1,2,d+5)+tuple(q+d+7 for q in t)


def release(d,t,n):
    if not t or t[-1]!=1 or type(n)!=int or n<1:
        raise ValueError("需要末空列的薄森林和正份数")
    f=marked(d,t);j=len(f)
    assert wy.bad_root(wy.encode(f,check=False)[-1])==1
    for v in [d+7,d+6,d+5]:
        f=wy.step(f,1,check=False)[:j]
        assert f[-1]==v
    y=wy.step(f,n,check=False)
    A=wy.encode(y,check=False)
    width=j-2
    for i in range(n+1):
        a=1+i*width
        assert A[a+1][a]==wy.extend((),a,d+1)
        for b,c in enumerate(A[a+width:],a+width):
            offset=(b-1)%width
            h=wy.extend((),a,d) if offset<2 or t[offset-2]==1 else wy.extend((),0,0)
            assert c[a]==h
            assert not any(c[a+1:a+width])
        if t[:-1]:assert tuple(v-y[a+2]+1 for v in y[a+2:a+width])==tuple(t[:-1])
    return y


def check_release(maxd=4,levels=4):
    tests=0
    for d in range(1,maxd+1):
        for i in range(levels):
            z=initial(d,i)
            for t in [(),(1,),(1,2),(1,1,2),z,z+z]:
                for n in [1,2,3]:
                    release(d,t+(1,),n)
                    tests+=1
    return tests


if __name__=='__main__':
    for d in [1,2,3]:print(d,sample(d),flush=True)
    print(check_release(),flush=True)
