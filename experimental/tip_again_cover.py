"""先给各个主点留一对尚未使用的高点和普通尾，按需截到这些位置。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from experimental.tip_again import Tip,G,gr,w,one,B,Block
from experimental.fork_forest_cover import State as Base, word,raw,write,o
from full.embedding import bt_standard
from low.native_bt import reachable

def setup(t,n,cert=False):
    d=t.d
    k=t.e-1
    p=0
    Q=word((k,)*(n+2))
    f=gr.step(t.form(),n+3)
    v=f[:-1]+(f[-1][:-1]+((0,B),),)
    if cert:
        assert reachable(gr.decode(f),gr.decode(v))
    f=gr.step(v,2*(n+1))
    slots=tuple(range(len(f)))
    marks={}
    anchors=[]
    for i in range(n+1):
        p,g=slots[0:2]
        tail=slots[-2]
        w0=tail-g
        f=write(f[:tail+1],g,Q,1,cert)
        anchors.append(p)
        marks[i]=(g,tail)
        slots=tuple(j+w0 for j in slots[2:-2])
    a=tuple(tuple(one(j,k)for j in range(i))for i in range(n+1))
    return Run(d,a,f[:tail+1],tuple(anchors),{},marks,tuple((k,)*(i+1)for i in range(n+1)),Q)


def full(s):
    pts=[]
    a=[]
    for i,c in enumerate(s.a):
        p=len(a)
        pts.append(p)
        v=[()]*p
        for j,h in enumerate(c):
            if h:v[pts[j]]=tuple((r,pts[b],e)for r,b,e in h[:-1])+(w.END,)
        c=tuple(v)
        a.append(c)
        if i in s.marks:
            a.append(c+(one(p,s.d+1),))
            a.append(c+(one(p,0),)*2)
    return tuple(a)

@dataclass
class Run:
    d:int
    a:tuple
    f:tuple
    pos:tuple
    types:dict
    marks:dict
    cold:tuple
    Q:tuple
    head=()
    live=Base.live
    features=Base.features
    price=Base.price

    def end(self,i):
        return self.marks[i][1] if i in self.marks else self.pos[i]

    def verify(self,stat):
        self.features()
        rows=[]
        for z,c in enumerate(self.f):
            q=[]
            val=()
            for p,h in c:
                val=o.add(val,gr.key(h,z))
                q.append((p,val))
            rows.append(q)
        def path(z,p,W):
            while z>p and W:z=next((q for q,v in rows[z]if v>=W),-1)
            assert z==p or not W,(z,p,W,self.marks,self.pos)
        assert len(self.pos)==len(self.a)==len(self.cold)
        for i,c in enumerate(self.a):
            z=self.pos[i]
            end=self.end(i)
            assert end<self.pos[i+1]if i+1<len(self.a)else end+1==len(self.f)
            vals={h:self.price(h,i)for h in c if h}
            if i in self.marks:
                g,u=self.marks[i]
                assert g==z+1 and self.f[g]==G(self.d,z)
                assert max(vals.values(),default=())<self.Q
                path(u,g,self.Q)
            for j,h in enumerate(c):
                if h:path(z,self.pos[j],vals[h])
            costs=[vals[h]for h in sorted(vals)]
            assert all(r<s for r,s in zip(costs,costs[1:]))
            stat['charges']+=len(vals)
        return self

    def advance(self,n,cert=False):
        x=len(self.a)-1
        if x in self.marks:
            g,z=self.marks[x]
            fee=max((self.price(h,x)for h in self.a[x]),default=())
            f=write(self.f,g,fee,n,cert)

            L=g+(z-g)*n
            v=self.a+(self.a[x]+(one(x,self.d+1),),self.a[x]+(one(x,0),)*2)
            a=raw.step(v,n)
            return Run(self.d,a,f[:L+1],self.pos+tuple(g+j*(z-g)for j in range(n+1)),
                       self.types|{x:Block(0,(),self.d)}, {p:w0 for p,w0 in self.marks.items()if p<x},
                       self.cold[:-1]+(None,)*(2+n),self.Q)
        c=w.bad_root(self.a[x])
        v=raw.step(self.a,n)
        older={k:q for k,q in self.types.items()if k<x}
        if c<0 or not n:
            length=self.end(x-1)+1 if x else 0
            return Run(self.d,v,self.f[:length],self.pos[:-1],older,self.marks,self.cold[:-1],self.Q)
        g=self.pos[c]
        dx=self.pos[-1]-g
        fpos=self.pos[:-1]+tuple(p+i*dx for i in range(1,n+1)for p in self.pos[c:-1])
        roles={**older,**{k+i*(x-c):q for i in range(1,n+1)for k,q in older.items()if k>=c}}
        marks={**self.marks,**{k+i*(x-c):(g+i*dx,p+i*dx)for i in range(1,n+1)
                     for k,(g,p) in self.marks.items() if k>=c}}
        z=Run(self.d,v,(),fpos,roles,marks,self.cold[:-1]+self.cold[c:-1]*n,self.Q)
        z.features()
        W=()
        for i in range(n):
            r=c+i*(x-c)
            y=r+(x-c)
            val=max(z.price(h,y)for h in v[y][r:y])
            val=tuple((t,gr._move(b,lambda p:(0,p[1]-i*dx)if not p[0]and p[1]>=g+i*dx else p))for t,b in val)
            W=max(W,val)
        assert W<self.price(self.a[x][c],x),(W,c,self.types,self.a[x],self.price(self.a[x][c],x),n)
        f=write(self.f,g,W,n,cert)
        z.f=f[:z.end(len(v)-1)+1]
        return z


def run(d,N=20,seed=488):
    st=Counter()
    rng=Random(seed)
    for e in range(1,d+2):
        t=Tip(d,e)
        assert w.standard(t.y())and bt_standard(t.bt())
        for n in range(5):
            first=setup(t,n,n<3)
            assert raw.step(t.table(),n)==full(first)
            for j in range(N):
                q=first
                path=[]
                try:
                    for i in range(60):
                        if not q.a:break
                        q.verify(st)
                        a=full(q)
                        k=rng.choice((0,0,0,0,0,1,1,1,1,2,2,3))if len(q.f)<500 and len(a)<24 else 0
                        if not i:k=j%4
                        path.append(k)
                        m=len(q.a)-1
                        cert=not st['moves']%142 and len(q.f)<100
                        z=q.advance(k,cert)
                        assert raw.step(a,k)==full(z),(a,full(z))
                        assert z.f<q.f
                        if cert:assert bt_standard(gr.decode(z.f))
                        if m in q.marks:st['release']+=1
                        st['moves']+=1
                        st['positive']+=int(k>0)
                        q=z
                    q.verify(st)
                except Exception:
                    print('FAIL',d,e,n,j,path,st,flush=True)
                    raise
    print(d,st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

