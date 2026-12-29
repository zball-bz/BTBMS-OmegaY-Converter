"""最高档与混合组的跨缝价格、初始选列以及逐步实际覆盖。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import raw_steps as raw
from full.embedding import bt_standard
from experimental.fork_rows_cover import word,write,cn,o
try:
    from experimental.crest_fork import Crest as Mix,Part,points,one,two,w,gr,bare
except ModuleNotFoundError:
    from crest_fork import Crest as Mix,Part,points,one,two,w,gr,bare
def first(d,h,p,g=None):
    v=(o.named(p,d),)
    if g is not None:
        v+=(o.named(g,h),)
    if h:
        v+=((h,()),)
    return v


def start(v,n,cert=False,limit=15000):
    marked={}
    extra=sum(q.width>1 for q in v.parts)*(n+1)
    f=v.code(n+extra)
    pos=tuple(range(len(f)))
    a=raw.step(v.table(),n)
    for t in range(n+1):
        p=(v.width+1)*t
        base=p+1
        for i,z in enumerate(v.parts,1):
            if z.tail:
                anchor=base-1 if i>1 else None
                for k in range(z.width):
                    marked[p,base+k]=(anchor,z)
            if z.width>1:
                g=pos[base]
                cutoff=pos[-(v.m+1)]
                width=cutoff-g
                W=first(v.d,z.h,pos[p],pos[base-1] if i>1 else None)+word(z.tail[:-1])
                if limit and width*z.width+g>limit:
                    raise ValueError("演示性展开过宽，端点转换不受此限制")
                f=write(f[:cutoff+1],g,W,z.width-1,cert)
                pos=(pos[:base+1]+tuple(g+j*width for j in range(1,z.width))
                  +tuple(x+width*(z.width-1)for x in pos[base+1:-v.m-1]))
            base+=z.width
    assert len(pos)==len(a)
    return State(v,a,f[:pos[-1]+1],pos,marked)


@dataclass
class State:
    v:Mix
    a:tuple
    f:tuple
    pos:tuple
    marks:dict

    def chart(self,stats):
        self.gam={}
        a=self.a
        for (p,g),(anchor,z) in self.marks.items():
            J=one(p,z.h+1)
            assert a[g][p]==one(p,self.v.d+1)
            if anchor is not None:assert a[g][anchor]>=J
            levels=[]
            for q in range((anchor if anchor is not None else p)+1,g):
                charge=a[g][q]
                if charge<two(p,z.h,q,0):continue
                assert self.marks.get((p,q))==(anchor,z)
                k=w.degree(charge)
                assert charge==two(p,z.h,q,k)
                while levels and levels[-1]<k:
                    levels.pop()
                levels.append(k)
            assert tuple(levels)<z.tail,(p,g,z,levels,self.v)
            self.gam[p,g]=tuple(levels)
            t=z.tail[cn.first_gap(self.gam[p,g],z.tail)]
            cap=two(p,z.h,g,t)
            for c in a[g+1:]:
                assert c[g]<=cap,(self.v,p,g,c[g],cap)
            stats['marked']+=1

    def poly(self,h,D,used=()):
        vals=cn.price(h,(used,)*(h[0][1]+1),D)
        return tuple(o.named(self.pos[q],t//2)if t%2 else (t//2,())for t,q in vals)

    def price(self,h):
        if not h:return ()
        p,b=h[0][1:]
        d=self.v.d
        firstroot=(o.named(self.pos[p],d),)
        if b==0:return firstroot
        if b==d+1 and len(h)==2:
            return firstroot+word((d,)*int(d>0)+self.v.top+(0,))
        if len(h)==2:
            return firstroot+word((b,))
        g=h[1][1]
        q=self.marks.get((p,g))
        if q is not None and q[1].h+1==b:
            anchor,z=q
            a=self.pos[anchor]if anchor is not None else None
            return first(d,z.h,self.pos[p],a)+self.poly(h[1:],z.tail,self.gam[p,g])
        assert b<=d,(h,self.v,self.a)
        return firstroot+(o.named(self.pos[g],b-1),)+(self.poly(h[1:],(b-1,)) if b>1 else ())

    def check(self,stats):
        self.chart(stats)
        assert len(self.a)==len(self.pos) and len(self.f)==self.pos[-1]+1
        assert all(i<j for i,j in zip(self.pos,self.pos[1:]))
        nodes=[]
        for x,c in enumerate(self.f):
            row=[]
            w0=()
            if c:assert c[0][1]!=bare
            for p,v in c:
                w0=o.add(w0,gr.key(v,x))
                row.append((p,w0))
            nodes.append(row)
        for x,c in enumerate(self.a):
            for i,h in enumerate(c):
                if not h:continue
                charge=self.price(h)
                y=self.pos[x]
                while y>self.pos[i]:
                    y=next((p for p,u in nodes[y] if u>=charge),-1)
                assert y==self.pos[i],(self.v,x,i,h,charge,y,self.pos,o.disp(self.f[:10]))
                stats['charges']+=1
        return self

    def move(self,n,stats,cert=False):
        x=len(self.a)-1
        c=w.bad_root(self.a[-1])
        a=raw.step(self.a,n)
        marks={(p,g):t for (p,g),t in self.marks.items() if g<x}
        if not n or c<0:
            pos=self.pos[:-1]
            return State(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,marks)
        W=max(self.price(k)for k in a[x][c:])
        assert W<self.price(self.a[x][c])
        z=self.pos[c]
        delta=self.pos[-1]-z
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(p+k*delta for k in range(1,n+1)for p in self.pos[c:-1])
        for k in range(1,n+1):
            shift=lambda t:t if t<c else t+k*(x-c)
            for (p,g),(anchor,v)in self.marks.items():
                if c<=g<x:
                    marks[shift(p),shift(g)]=(None if anchor is None else shift(anchor),v)
        child=State(self.v,a,f[:pos[-1]+1],pos,marks)
        return child


def run(D=2,L=2,M=2,N=2,cycles=20,seed=7218):
    rng=Random(seed)
    stats=Counter()
    for v in points(D,L,M,N):
        stats['points']+=1
        for n in range(3):
            t=start(v,n,cert=n==0).check(stats)
            stats['starts']+=1
            stats['max']=max(stats['max'],len(t.f))
            for i in range(cycles):
                if not t.a:break
                k=0 if len(t.f)>160 or len(t.a)>22 else rng.choice((0,0,1,1,2))
                t=t.move(k,stats,n==0 and i<3)
                if t.a:t.check(stats)
                stats['steps']+=1
    return dict(stats)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
