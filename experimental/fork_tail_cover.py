"""终段把先前最后一组的价接到末次对角向量之前。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from itertools import combinations_with_replacement
from full import raw_steps as rw,weak_y as w,grades as gr
from experimental.fork_tail import Tail,level,lead,word
from experimental.fork_rows_cover import write,o
from experimental.fork_series_cover import Cover,cn
from experimental.fork_series import Series,Block


def fee(v,p):
    return word(v.head)+(o.named(p,v.d),)+word(level(v.last))

def start(v,n,cert=False,limit=250000):
    assert v.degrees[-1]==0
    groups=v.source.blocks
    d=v.d
    a=rw.step(v.table(),n)
    end=v.degrees[:-1]
    jobs=[q.m-1+int(q.high(d) and i+1<len(groups))for i,q in enumerate(groups)]
    width=len(end)+n+sum(1 for i in jobs if i)+int(bool(v.head))+int(v.last.high(d))
    f=gr.step(v.form(),width)
    slots=tuple(range(len(f)))
    types={}
    if v.head:
        g=len(f)-1
        f=write(f,0,word(v.head),len(v.head),cert)
        slots=tuple(j+g*len(v.head)for j in slots[:g])
        early=tuple(i*g for i in range(len(v.head)))
    else:early=()
    u=0
    for j,(q,amount) in enumerate(zip(groups,jobs)):
        p,g=slots[u:u+2]
        types[u+len(v.head)]=q
        if amount:
            gap=slots[-1]-g
            f=f[:slots[-1]+1]
            if len(f)+amount*gap>limit:raise ValueError("展示位移超过限额")
            tail=q.tail if q.high(d)and j+1<len(groups)else q.tail[:-1]
            W=word(v.head)+(o.named(p,d),)+word(((q.h,)if q.h else ())+tail)
            f=write(f,g,W,amount,cert)
            slots=slots[:u+2]+tuple(g+l*gap for l in range(1,amount+1))+tuple(t+gap*amount for t in slots[u+2:-1])
        u+=1+q.m
    n0=u+len(v.head)
    owner=n0-v.last.m-1
    return TailCover(d,a,f[:slots[-1]+1],early+slots,types,v.head,v,{i:owner for i in range(n0,len(a))})

@dataclass
class TailCover(Cover):
    plan:Tail|None=None
    roots:dict|None=None
    def features(self):
        super().features()
        self.stamps={}
        for x,p in self.roots.items():
            quota=[]
            for i,h in enumerate(self.a[x]):
                if h and h[0][1]==i and i in self.roots:
                    assert self.roots[i]==p
                    k=w.degree(h)
                    while quota and quota[-1]<k:quota.pop()
                    quota.append(k)
            self.stamps[x]=tuple(quota)
            assert self.stamps[x]<=self.plan.degrees[:-1], (self.plan,x,self.stamps[x])
    def price(self,h,x):
        if not h or h[0][1]not in self.roots:
            return super().price(h,x)
        p=h[0][1]
        v=self.plan
        q=self.roots[p]
        assert x in self.roots and q==self.roots[x]
        value=fee(v,self.pos[q])
        val=cn.price(h,(self.stamps[p],)*(p+1),v.degrees[:-1])
        for t,i in val:
            value=o.add(value,(t//2,()) if not t%2 else o.named(self.pos[i],t//2))
        return value

    def move(self,n,cert=False):
        self.check()
        x=len(self.a)-1
        c=w.bad_root(self.a[x])
        v=rw.step(self.a,n)
        older={k:q for k,q in self.types.items()if k<x}
        prev={k:q for k,q in self.roots.items()if k<x}
        if c<0 or not n:
            pos=self.pos[:-1]
            return TailCover(self.d,v,self.f[:pos[-1]+1]if pos else (),pos,older,self.head,self.plan,prev)
        g=self.pos[c]
        dx=self.pos[-1]-g
        fpos=self.pos[:-1]+tuple(p+i*dx for i in range(1,n+1)for p in self.pos[c:-1])
        roles={**older,**{k+i*(x-c):q for i in range(1,n+1) for k,q in older.items() if k>=c}}
        last={**prev,**{k+i*(x-c):q+i*(x-c)if q>=c else q for i in range(1,n+1) for k,q in prev.items() if k>=c}}
        z=TailCover(self.d,v,(),fpos,roles,self.head,self.plan,last)
        z.features()
        W=()
        for i in range(n):
            r=c+i*(x-c)
            y=r+(x-c)
            val=max(z.price(h,y) for h in v[y][r:y])
            val=tuple((t,gr._move(b,lambda p:(0,p[1]-i*dx) if not p[0]and p[1]>=g+i*dx else p))for t,b in val)
            W=max(W,val)
        assert W<self.price(self.a[x][c],x),(W,c,self.types,self.a[x],self.price(self.a[x][c],x),n)
        f=write(self.f,g,W,n,cert)
        z.f=f[:fpos[-1]+1]
        return z

def samples(d,num,seed=4357):
    rng=Random(seed)
    for _ in range(num):
        blocks=[]
        for j in range(rng.randint(1,3)):
            h=rng.randrange(d+1)
            tail=tuple(sorted(rng.choices(range(h+1),k=rng.randrange(4)),reverse=True))
            r=rng.randint(h,d)
            blocks.append(Block(h,tail,r))
        series=Series(d,tuple(sorted(blocks,reverse=True)))
        head=rng.choice([(),(),(d+1,),(d+3,d+2)])
        tail=tuple(sorted(rng.choices(range(d+1),k=rng.randrange(5)),reverse=True))+(0,)
        yield Tail(series,tail,head)

def run(d,num=100,seed=749):
    rng=Random(seed)
    s=Counter()
    for v in samples(d,num,seed):
        for n in (0,1,2):
            script=[]
            try:
                a=start(v,n,not s['cases']%18 and n==1)
                a.check()
                s['cases']+=1
                for k in range(39):
                    if not a.a:break
                    i=rng.choice([0,0,1,1,1,2])if len(a.a)<23 and len(a.f)<250 else 0
                    script.append(i)
                    a=a.move(i,not s['steps']%173 and len(a.f)<50)
                    s['steps']+=1
                    s['positive']+=int(i>0)
                a.check()
            except Exception:
                print('FAIL',v,n,script,flush=True)
                raise
    return s
if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
