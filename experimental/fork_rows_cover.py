"""多高点分叉的非连续选列，含右端补列和一次 Y→BT 真支。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from experimental import cnf_upper as cn, m_open as o
from experimental.fork_rows import Row,gr,w,B,one,channel
from low.native_bt import reachable
from full.embedding import bt_standard

def word(ds):
    return tuple((d,())for d in ds)

def base(q,p):
    return (o.named(p,q.d),)+word((q.h,)*bool(q.h))

def write(f,a,W,n,cert):
    x=len(f)-1
    price=()
    for i,(p,h) in enumerate(f[x]):
        new=o.add(price,gr.key(h,x))
        if new>W:break
        price=new
    else:raise ValueError("末列累计费用不足")
    m=0
    while m<min(len(price),len(W))and price[m]==W[m]:m+=1
    keep=f[x][:i]+tuple((p,o.unkey(x,h))for h in W[m:])
    cap=f[:-1]+(keep+((a,B),),)
    u=gr.step(cap,n)
    if cert:
        b,r,s=map(gr.decode,(f,cap,u))
        assert bt_standard(b) and bt_standard(s)
        assert b>s and reachable(b,r)
    return u

def seed(q,n,cert=True,limit=50000):
    if not q.alias and not q.plus:raise ValueError("负号正末次先降低")
    y=w.step(q.y(),n)
    if q.alias:
        f=q.groups(n+q.m-1)
        return Cover(q,y,f,tuple(range(len(f))))
    if q.m==1:
        f=q.groups(n)
        return Cover(q,y,f,tuple(range(len(f))))
    # 取 2n+2 对，每组最后消耗一次 p'，从左到右处理。
    f=q.groups(2*n+1)
    points=tuple(range(len(f)))
    for s in range(n+1):
        f=f[:points[-2]+1]
        k=(q.m+1)*s
        p,g=points[k:k+2]
        W=base(q,p)+word(q.inner[:-1])
        gap=len(f)-1-g
        if limit and len(f)+gap*(q.m-1)>limit:
            raise ValueError("展示性覆盖表超过给定限宽。换算本身不需要造覆盖表")
        f=write(f,g,W,q.m-1,cert)
        pts=points[:k+2]+tuple(g+l*gap for l in range(1,q.m))
        # 保留 g 以前的各组含已展开的多个高点，后续各对都用最后的像。
        points=pts+tuple(x+gap*(q.m-1) for x in points[k+2:-2])
    return Cover(q,y,f[:points[-1]+1],points)

class Chart:
    def __init__(self,q,y,pos):
        self.q=q
        self.pos=pos
        self.s=q.inner[:-1] if q.alias else q.inner
        self.a=w.encode(y,check=False)
        self.gam={}
        for x,c in enumerate(self.a):
            for p,h in enumerate(c):
                if h!=one(p,q.d+1):continue
                budget=[]
                for g in range(p+1,x):
                    if (p,g)not in self.gam:continue
                    if c[g]<channel(p,q.j,g,0):continue
                    k=w.degree(c[g])
                    assert c[g]==channel(p,q.j,g,k)
                    while budget and budget[-1]<k:budget.pop()
                    budget.append(k)
                assert tuple(budget)<=self.s and (q.alias or tuple(budget)<self.s)
                self.gam[p,x]=tuple(budget)
    def price(self,h):
        if not h:return ()
        q=self.q
        p,u=h[0][1:]
        a=self.pos[p]
        z=(o.named(a,q.d),)
        if u==0:return z
        if u==q.d+1:
            assert len(h)==2
            return z+word((q.d,0))
        if u==q.j and len(h)>2 and (p,h[1][1]) in self.gam:
            g=h[1][1]
            val=cn.price(h[1:],(self.gam[p,g],)*(g+1),self.s)
            z=base(q,a)
        else:
            degree=min(i for i in (q.h,q.j,q.r,q.d)if i>=u)
            val=cn.price(h,((),)*(p+1),(degree,))
        return z+tuple((t//2,()) if not t%2 else o.named(self.pos[i],t//2)for t,i in val)

@dataclass
class Cover:
    q: Row
    y: tuple
    f: tuple
    pos:tuple
    def check(self):
        assert len(self.y)==len(self.pos)
        assert not self.pos or self.pos[-1]+1==len(self.f)
        assert all(x<y for x,y in zip(self.pos,self.pos[1:]))
        ch=Chart(self.q,self.y,self.pos)
        nodes=[]
        for x,c in enumerate(self.f):
            assert not c or c[0][1]!=B
            s=()
            row=[]
            for p,h in c:
                s=o.add(s,gr.key(h,x))
                row.append((p,s))
            nodes.append(row)
        for x,c in enumerate(ch.a):
            for p,h in enumerate(c):
                if not h:continue
                W=ch.price(h)
                r=self.pos[x]
                while r>self.pos[p]:
                    r=next((z for z,v in nodes[r] if v>=W),-1)
                assert r==self.pos[p],(self.q,x,p,h,W,self.y,self.pos,o.disp(self.f)[:480])
        return ch
    def move(self,n,cert=True):
        ch=self.check()
        a=ch.a
        c=w.bad_root(a[-1]);x=len(a)-1
        v=w.step(self.y,n,check=False)
        if not n or c<0:
            pos=self.pos[:-1]
            return Cover(self.q,v,self.f[:pos[-1]+1] if pos else (),pos)
        b=w.encode(v,check=False)
        Q=max(ch.price(b[x][i])for i in range(c,x))
        assert Q<ch.price(a[x][c]),(self.q,Q,ch.price(a[x][c]),c,x,self.y)
        s=self.pos[c];dx=self.pos[-1]-s
        f=write(self.f,s,Q,n,cert)
        pos=self.pos[:-1]+tuple(i+dx*j for j in range(1,n+1)for i in self.pos[c:-1])
        return Cover(self.q,v,f[:pos[-1]+1],pos)

def samples(d=2,m=3):
    from itertools import combinations_with_replacement
    for j in range(1,d+1):
        for a in range(2,m+1):
            for ds in combinations_with_replacement(range(j-1,-1,-1),a):
                for i in range(j-1,d+2):
                    v=Row(d,j,ds,i)
                    if v.plus or v.alias:yield v

def test(d=2,m=3,runs=5,seedno=72,cert=True):
    rng=Random(seedno)
    stat=Counter()
    for v in samples(d,m):
        stat["points"]+=1
        for n in range(3):
            c=seed(v,n,cert=cert)
            c.check()
            size=len(c.f)
            stat["widest"]=max(stat["widest"],size)
            stat["start"]+=1
            for u in range(runs):
                z=c
                trace=[]
                for l in range(30):
                    if not z.y:break
                    r=rng.choice((0,0,1,1,2))if len(z.y)<16 and len(z.f)<240 else 0
                    trace.append(r)
                    try:z=z.move(r,cert and not u and len(z.f)<=110)
                    except Exception:
                        print("failure",v,n,trace,z.y,z.pos,flush=True)
                        raise
                    stat["moves"]+=1
                    if r:stat["positive"]+=1
    return dict(stat)

if __name__=="__main__":
    import sys
    print(test(*map(int,sys.argv[1:])))
