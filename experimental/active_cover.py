"""活动门的上界。对完整真 BT 表复演按位置分价的每一笔下降。"""
from __future__ import annotations
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step,reachable,_prefix,_word
from . import dormant as dm,cnf_upper as cn
from .ledge_alias import live
from .active_points import Active


class Chart:
    def __init__(self,y,q:Active,offset):
        self.q=q
        self.y=y
        d=q.d
        self.a=t=w.encode(y,check=False)
        self.ps=ps=tuple(map(cn.summary,t))
        self.fold=not q.head and bool(q.copies)
        self.start=[]
        self.weak=[]
        self.idx=[]
        self.high={}
        self.marks={}
        self.parents={}
        self.tab={}
        self.offset=offset
        x0=offset
        for j,c in enumerate(t):
            if not any(c):root=j
            self.start.append(root)
            self.weak.append(w.extend((),root,0))
            self.idx.append(x0)
            x0+=int(any(c)or not self.fold)
            for i,h in enumerate(c):
                if not h:continue
                p,k=h[0][1:]
                if not self.last(p):continue
                if k<=d:continue
                assert k==d+1 and ps[j]==q.levels or len(h)>=3
                if len(h)!=2:continue
                if i==p:
                    assert j not in self.high
                    chain=(p,)+tuple(i for i in range(p+1,j)if c[i]==h)
                    assert len(chain)<=q.copies+1
                    self.high[j]=chain
                    if len(chain)==q.copies+1:
                        assert all(z<self.weak[j] for z in c[chain[-1]+1:])
                        self.marks[j]=chain[-1]
                        self.parents.setdefault(chain[-1],[]).append(j)
        self.width=x0
        for j,c in enumerate(t):
            for i,h in enumerate(c):
                if i in self.marks and h:
                    assert h<=self.weak[i]
                if i in self.high and h:assert h<=w.extend((),self.high[i][0],d+1)
            if not q.copies:
                self._free(j,c)
            else:self._shared(j,c)

    def live(self,i,x):
        return any(j==x or j<x and self.a[x][j]>=self.weak[j]for j in self.parents.get(i,()))
    
    def last(self,p):
        return self.ps[p]!=self.q.levels and cn.first_gap(self.ps[p],self.q.levels)==len(self.q.head)

    def _free(self,x,c):
        d=self.q.d
        b=-1
        n=0
        for i,h in enumerate(c):
            if not h or h[0][1]!=i or not self.last(i):continue
            if self.live(i,x):b,n=i,0
            self.tab[x,i]=b,n
            if h[0][2]==d:n+=1

    def _shared(self,x,c):
        d=self.q.d
        scan={}
        for i,h in enumerate(c):
            if i not in self.high:continue
            chain=self.high[i]
            p=chain[0]
            H=w.extend((),p,d+1)
            if h<w.extend(H,i,0):continue
            if len(chain)<self.q.copies:
                self.tab[x,i]=(i,0)
                continue
            if len(chain)>self.q.copies:continue
            z=chain[-1]
            b,n=scan.get(z,(z,1))
            if self.live(i,x):b,n=i,0
            self.tab[x,i]=b,n
            if h==w.extend(H,i,d):n+=1
            scan[z]=b,n

    def price(self,x,i,h):
        if not h:return ()
        p,k=h[0][1:]
        d=self.q.d
        def move(v):
            return tuple((t,self.idx[r]if t%2 else r)for t,r in v)
        def vector(h,level=d):
            return move(cn.price(h,((),)*(h[0][1]+1),(level,)))
        if not self.last(p):return move(cn.price(h,self.ps,self.q.levels))
        pre=cn.word(self.q.head)
        def old(s):
            return ((2*d+1,self.idx[s]),)if s>=0 else ()
        if self.fold and p==self.start[x]:
            assert h==w.extend((),p,0)
            return ((1,-1),)*(1 if i==p else 2)
        if k==d+1 and len(h)==2:
            if self.marks.get(x)==i:return pre+old(i)
            return pre+((2*d+2,0),)
        if self.q.copies:
            if k<=d:return pre+old(p)+vector(h)
            h=h[1:]
        u=h[0][1]
        b,n=self.tab[x,u]
        degree=self.q.degree if b==u and (not self.q.copies or len(self.high[u])==self.q.copies) else d
        return pre+old(b)+((2*d,0),)*n+vector(h,degree)

    def covers(self,b):
        if self.width!=len(b):raise ArithmeticError(("宽",self.width,len(b)))
        paths=tuple(dm._column(c,x,self.q.d)for x,c in enumerate(b))
        for x,c in enumerate(self.a):
            if not any(c):continue
            if self.fold and x==self.start[x]+1:
                assert not b[self.idx[x]]
                continue
            assert b[self.idx[x]] and b[self.idx[x]][0][1]
            for i,h in enumerate(c):
                if not h:continue
                P=self.price(x,i,h)
                u=self.idx[x]
                while u>self.idx[i]:
                    u=next((a for v,a in paths[u]if v>=P),-1)
                if u!=self.idx[i]:
                    raise ArithmeticError(('不覆盖',x,i,w.pairs(h),P,self.idx,self.q,self.y))
        return self

def initial(q,n,*,check=True):
    r,k=q.copies,len(q.head)
    y=w.step(q.raw(),n,check=False)
    offset=0
    if not k:
        b=q.run(len(y)-1-r-int(bool(r)))
    elif not r:
        b=q.run(len(y)-1)
    else:
        count=2*n+1
        src=q.run(count+1)
        short=src[:-1]+(src[-1][:-1]+((0,()),),)
        if check:assert reachable(src,short)
        width=len(short)-1
        pos=((k+width)//width)*width
        offset=pos-k-1
        b=bt_step(short,pos//width+1)[:len(y)+offset]
    assert b<q.bt()
    if check:assert bt_standard(b)
    return Chart(y,q,offset).covers(b),b


def descend(f,b,n,*,check=True):
    y,q=f.y,f.q
    x=len(y)-1
    if x<0:raise ValueError("需要非空输入")
    r=f.start[x]
    z=w.step(y,n,check=False)
    t=Chart(z,q,f.offset)
    if f.fold and x==r:
        ans=b
    elif not n or x<=r+int(f.fold):
        ans=b[:-1]
    else:
        p=w.bad_root(f.a[x])
        if f.fold and p==r:cost=()
        else:
            cost=max(t.price(x,i,t.a[x][i])for i in range(p,x))
            if x in f.marks:cost+=((2*q.d,0),)*(n-1)
            if f.fold and p==r+1:cost=max(cost,((1,-1),))
            assert cost<f.price(x,p,f.a[x][p]),(f.y,q,n,p,cost,f.price(x,p,f.a[x][p]))
        cap=dm._ordinary(b,f.idx[p],cost,q.d,check)
        ans=bt_step(cap,n)
    assert ans<b or ans==b and x==r and f.fold
    if check:assert bt_standard(ans)
    return t.covers(ans),ans

