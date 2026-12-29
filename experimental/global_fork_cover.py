"""全额层后的低价分叉。只有一整份返回时恢复全额出口。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from experimental.fan_cover import read,State as Ordinary
from experimental.fork_rows_cover import write,o
try:
    from .global_fork import *
except ImportError:
    from global_fork import *


@dataclass
class Frame(Ordinary):
    group:Rooted

    def chart(self,stats):
        super().chart(stats)
        self.hi={}
        self.ps=tuple(cn.summary(c)for c in self.a)
        for j,c in enumerate(self.a):
            for p,h in enumerate(c):
                if h!=plus((),p,self.v.d+1)or not self.last(p):continue
                t=tuple(i for i,k in enumerate(c)if k==h)
                assert len(t)<=self.group.r+1
                self.hi[j]=t

    def last(self,p):
        return self.ps[p]!=self.group.levels and cn.first_gap(self.ps[p],self.group.levels)==self.group.p

    def price(self,h,x=None):
        if not h:return ()
        p=h[0][1]
        if not self.last(p):
            v=cn.price(h,self.ps,self.group.levels)
            return tuple(o.named(self.pos[g],k//2)if k%2 else (k//2,())for k,g in v)
        W=tuple((k,())for k in self.group.head)
        if len(h)==2 and h[0][2]==self.v.d+1:
            roots=self.hi[x]
            if len(roots)==self.group.r+1:
                return W+read(self.v.cap,{0:self.pos[roots[-1]]})
            return W+(self.group.D,)
        return W+super().price(h)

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
            money={}
            for i,h in enumerate(c):
                if not h:continue
                charge=self.price(h,x)
                money[h]=min(charge,money.get(h,charge))
                y=self.pos[x]
                while y>self.pos[i]:
                    y=next((p for p,u in nodes[y] if u>=charge),-1)
                assert y==self.pos[i],(self.v,x,i,h,charge,y,self.pos,o.disp(self.f[:10]))
                stats['charges']+=1
            order=[money[h]for h in sorted(money)]
            assert all(a<b for a,b in zip(order,order[1:])),(self.v,x,money)
        return self

    def move(self,n,stats,cert=False):
        x=len(self.a)-1
        c=w.bad_root(self.a[-1])
        a=raw.step(self.a,n)
        marks={g:t for g,t in self.marks.items()if g<x}
        if not n or c<0:
            pos=self.pos[:-1]
            return Frame(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,marks,self.group)
        W=max(self.price(k)for k in a[x][c:])
        assert W<self.price(self.a[x][c],x),(self.v,c,W,self.a)
        z=self.pos[c]
        delta=self.pos[-1]-z
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(p+k*delta for k in range(1,n+1)for p in self.pos[c:-1])
        for k in range(1,n+1):
            shift=lambda t:t if t<c else t+k*(x-c)
            for g,(J,anchor,t)in self.marks.items():
                if c<=g<x:
                    marks[shift(g)]=(w.moved(J,c,k*(x-c)),shift(anchor),t)
        return Frame(self.v,a,f[:pos[-1]+1],pos,marks,self.group)



def align(obj,f,base,cert=False):
    if not obj.head:return f[:base],tuple(range(base))
    W=tuple((k,())for k in obj.head)
    l=(obj.p+base-1)//base
    f=write(f[:base+1],0,W,l,cert)
    pos=tuple(range(base*l-obj.p,base*(l+1)))
    assert len(f)==pos[-1]+1
    return f,pos


def start(obj,n,cert=False,limit=60000):
    assert obj.local.case=='plus'
    v=obj.v
    r=obj.r
    marks={}
    extra=sum(q.width>1 for q in v.parts)*(n+1)
    f=gr.step(obj.form(),n+extra+bool(obj.head))
    f,pos=align(obj,f,1+r+(n+extra)*(v.m+1)+v.m,cert)
    a=raw.step(obj.table(),n)
    ends=v.ends
    head=tuple((k,())for k in obj.head)
    if v.top and v.m==1:raise ValueError('独立的次串用 middle_relay')
    for t in range(n+1):
        p=obj.q+(v.width+1)*t
        for i,z in enumerate(v.parts,1):
            base=p+ends[i-1]+1
            if z.tail:
                J=obj.branch_fee(v.data[5][i-1],p)
                for k in range(z.width):
                    marks[base+k]=(J,base-1,z.tail)
            if z.width>1:
                g=pos[base]
                cutoff=pos[-(v.m+1)]
                width=cutoff-g
                W=head+read(v.fees[i-1][:-1],{j:pos[p+ends[j]]for j in range(i)})
                if limit and width*z.width+g>limit:raise ValueError("报告长度上限")
                f=write(f[:cutoff+1],g,W,z.width-1,cert)
                pos=(pos[:base+1]+tuple(g+j*width for j in range(1,z.width))
                  +tuple(x+width*(z.width-1)for x in pos[base+1:-v.m-1]))
    assert len(pos)==len(a)
    return Frame(v,a,f[:pos[-1]+1],pos,marks,obj)


def run(D=2,L=2,M=3,N=200,seed=285,cycles=14):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for x in source:
        if stats['rows']>=N:break
        if x.local.case!='plus' or x.v.top and x.v.m==1:continue
        stats['rows']+=1
        if x.local.i<=x.d:stats['lower']+=1
        for n in range(3):
            try:
                z=start(x,n,not n and stats['rows']%8==1).check(stats)
                for i in range(cycles):
                    if not z.a:break
                    k=0 if len(z.f)>320 or len(z.a)>24 else rng.choice((0,0,1,1,2,3))
                    z=z.move(k,stats,n==0 and i==0 and stats['rows']%5==1)
                    if z.a:z.check(stats)
                    stats['moves']+=1
            except:print('case',x,n);raise
    return stats


if __name__=='__main__':print(run())


def begin_body(obj,n,cert=False,limit=30000):
    q=obj.local
    v=q.v
    t=raw.step(obj.table(),n)
    assert q.case=='body'
    extra=(n+1)*sum(z.width>1 for z in v.parts[q.c:])+int(q.c>1 and v.parts[0].width>1)
    pre=v.parts[0].width-1 if q.c==1 else 0
    m=v.m
    c=q.c
    delta=m+1-c
    width=v.width-q.yroot+1
    idx=n+extra+pre
    f=gr.step(obj.form(),idx+bool(obj.head))
    size=obj.r+1+v.m+idx*delta
    f,pos=align(obj,f,size,cert)
    if pre:
        pos=pos[:obj.q+1]+tuple(pos[obj.q+1+i*delta]for i in range(pre))+pos[obj.q+1+pre*delta:]
    marks={}
    ends=v.ends
    root=obj.q+q.yroot
    head=tuple((k,())for k in obj.head)
    for repeat in range(n+1):
        def move(r):return r if r<root else r+repeat*width
        for s,z in enumerate(v.parts,1):
            if s<c and repeat or not z.tail:continue
            orig=obj.q+v.ends[s-1]+1
            a=move(orig-1)
            J=w.moved(obj.branch_fee(v.data[5][s-1],obj.q),root,repeat*width)
            for k in range(z.width):
                if repeat and orig+k<root:continue
                marks[move(orig+k)]=(J,a,z.tail)
            if z.width==1 or s==c:continue
            base=move(orig)
            g=pos[base]
            cut=pos[-delta]
            dist=cut-g
            W=head+read(v.fees[s-1][:-1],{j:pos[move(obj.q+ends[j])]for j in range(s)})
            if limit and dist*z.width+g>limit:raise ValueError("展示性展开宽度已到限")
            f=write(f[:cut+1],g,W,z.width-1,cert)
            pos=pos[:base+1]+tuple(g+j*dist for j in range(1,z.width))+tuple(x+dist*(z.width-1)for x in pos[base+1:-delta])
    assert len(pos)==len(t),(q.label(),n,len(pos),len(t))
    return Frame(v,t,f[:pos[-1]+1],pos,marks,obj)


def run_body(D=2,L=2,M=3,N=200,seed=285,cycles=14):
    stats=Counter();rng=Random(seed)
    source=list(entries(D,L,M))
    rng.shuffle(source)
    for x in source:
        if stats['rows']>=N:break
        if x.local.case!='body':continue
        stats['rows']+=1
        for n in range(3):
            try:
                z=begin_body(x,n,not n and stats['rows']%8==1).check(stats)
                for i in range(cycles):
                    if not z.a:break
                    k=0 if len(z.f)>320 or len(z.a)>24 else rng.choice((0,0,1,1,2,3))
                    z=z.move(k,stats,n==0 and i==0 and stats['rows']%5==1)
                    if z.a:z.check(stats)
                    stats['moves']+=1
            except:print('case',x,n);raise
    return stats
