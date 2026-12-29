"""先一组两对价，再任意多个弱降单对价。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from experimental.three import pay,G,B as bare
from full import grades as gr, weak_y as w
from full.polynomial_y import product,solve
from full.mass_y import act


def one(p,u):return w.extend((),p,u)

def double(p,h,q,b):return w.extend(one(p,h+1),q,b)


def descending(v):
    return all(a>=b for a,b in zip(v,v[1:]))


@dataclass(frozen=True)
class Fusion:
    d:int
    h:int
    tail:tuple[int,...]
    low:tuple[int,...]
    r:int

    def __post_init__(self):
        if not self.tail or not self.low:raise ValueError('两种价都应出现')
        if any(type(v)is not int for v in (self.d,self.h,self.r,*self.tail,*self.low)):
            raise ValueError('参数应为自然数')
        if not (0<=self.h<self.d and self.h<=self.r<=self.d):
            raise ValueError('需要 0≤h<d 及 h≤r≤d')
        for row in self.tail,self.low:
            if not descending(row) or not (0<=row[-1]<=row[0]<=self.h):
                raise ValueError('两串次数都须在 0 与 h 之间且非增')

    @property
    def width(self):return len(self.tail)

    @property
    def m(self):return len(self.low)+1

    @property
    def j(self):return self.h+1

    def table(self):
        q=tuple(double(0,self.h,i,b)for i,b in enumerate(self.tail,1))
        f=(one(0,self.d+1),)+q+tuple(one(0,b)for b in self.low)
        return tuple(f[:i] for i in range(len(f)))+((one(0,self.r+1),)+f[1:],)

    @lru_cache(maxsize=1024)
    def y(self):
        return w.decode(self.table())

    def fee(self,p,s):
        h=self.h if s==1 else self.low[s-2]
        word=pay(p+s,self.d,h,p+s+1,p)
        if s==1:word+=tuple((p+1,(b,()))for b in self.tail)
        return word

    @lru_cache(maxsize=4096)
    def rows(self,p=0):
        cols=[G(self.d,p)]
        for s in range(1,self.m+1):
            g=p+s
            f=self.fee(p,s)
            rem=gr.rest(cols[-1],g,f,g+1)
            if s==self.m:
                rem=tuple((q,t)for q,t in rem if q!=p)
                if self.h<self.r:rem+=((p,(self.r,())),)
                rem+=((p,bare),)
            cols.append(f+rem)
        return tuple(cols)

    def form(self):return ((),)+self.rows()

    def bt(self):return gr.decode(self.form())

    def at(self,bt):return self.bt() if bt else self.y()

    def code(self,n):
        if type(n)is not int or n<0:raise ValueError('支号应为非负整数')
        f=[()]
        for i in range(n+1):
            c=self.rows(i*(self.m+1))
            f+=c[:-1]
            if i<n:f.append(c[-1][:-1])
        return tuple(f)

    @classmethod
    def read_form(cls,f):
        if len(f)<4 or f[0] or not f[1] or any(len(c)<2 for c in f[2:]):
            return None
        d=f[1][0][1][0]
        s=[b for p,(b,_) in f[2][1:] if p==1]
        h=s[0] if s else 0
        tail=tuple(s[int(h>0):])
        low=tuple(c[1][1][0] if c[1][0]==i else 0 for i,c in enumerate(f[3:],2))
        r=f[-1][-2][1][0]if f[-1][-2][0]==0 else h
        try:v=cls(d,h,tail,low,r)
        except ValueError:return None
        return v if v.form()==f else None

    @classmethod
    def read_y(cls,y):
        if len(y)<4 or y[0]!=1 or y[1]<4:return None
        a=w.encode(y,check=False)
        c=a[-1]
        if len(c[1])!=3:return None
        l=1
        while l<len(c) and len(c[l])==3:l+=1
        try:v=cls(y[1]-3,c[1][0][2]-1,tuple(map(w.degree,c[1:l])),
                  tuple(map(w.degree,c[l:])),w.degree(c[0])-1)
        except ValueError:return None
        return v if v.table()==a else None


def convert(bt,t):
    q=Fusion.read_form(gr.encode(t,check=False)) if bt else Fusion.read_y(t)
    if q is None:raise ValueError('不是双对后接单对的表')
    return q.at(not bt)


def points(D=3,L=2,M=2):
    from itertools import combinations_with_replacement as combos
    for d in range(1,D+1):
        for h in range(d):
            for r in range(h,d+1):
                for b in range(1,L+1):
                    for tail in combos(range(h,-1,-1),b):
                        for n in range(1,M+1):
                            for low in combos(range(h,-1,-1),n):
                                yield Fusion(d,h,tail,low,r)


def test(D=3,L=3,M=3):
    from full.embedding import bt_standard
    from low.native_bt import bt_step
    xy={}
    for q in points(D,L,M):
        y=q.y()
        assert w.standard(y)
        b=q.bt()
        assert bt_standard(b)
        assert q==Fusion.read_y(y)==Fusion.read_form(q.form())
        assert y==convert(True,b) and b==convert(False,y)
        for n in range(3):
            assert gr.decode(q.code(n))==bt_step(b,n)
        assert y not in xy
        xy[y]=b
    vals=[xy[y]for y in sorted(xy)]
    assert all(a<b for a,b in zip(vals,vals[1:]))
    return len(xy)


if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))
