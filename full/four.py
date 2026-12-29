"""四位标准词的完整公式表。status 把双向推导与待证的配对分开。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import cached_property,lru_cache
from experimental.descending_row import Line,bound
from experimental.tip_row import TipRow, maximum as tip_end
from experimental.ridge_line import RidgeLine,digits
from experimental.paid_four import Paid,band
from experimental.three import Three,letter,locate_form,B
from experimental.fan import plus
from experimental.fan_drop import bill
from .four_words import Row
from .copied_digit import DigitRow
from . import grades as gr,weak_y as w,raw_steps as raw

@lru_cache(maxsize=2048)
def end(a,b):
    z=Three(a,b)
    if b<=a:return bound((a,b))
    if b==a+1:return tip_end(a)
    if a==2:return 8
    if b<z.top:return band(a,b)[1]
    if b==z.top:return digits(a)[3]
    t=b-z.top-1
    if not t:
        from experimental.direct_zero import upper
        return upper(a-2)
    return DigitRow((a-2,t),0).end+t+1

def seam_tip(e):
    """第二名称在最高前缀的右端。保持次数压缩。"""
    W=tuple((d,0 if r==1 else r)for d,r in e.W)
    h=e.h
    k=0
    if h is not None:
        k=h+1
        W=W[:-1]
        if W[-1]==(h,-1):W=W[:-1]
    return e.form()[:2]+(bill(W,1,2)+((1,letter(2,k)),),)

def high(a,b,c,t):
    from experimental.direct_hot import Hot
    from experimental.direct_seam_wide import mode
    from experimental.direct_shadow_mix import Compact
    from experimental.direct_shadow_root import Root
    from experimental.direct_pivot import Pivot
    from experimental.direct_gate import Gate
    from experimental.direct_zero import trim
    D=a-2
    if not t and c==end(a,b):
        return "direct_top",((),((0,(D,())),(0,B),(0,B)))
    if t:
        z=DigitRow((D,t),0)
        if c>z.end:
            return "direct_top",((),((0,(D,())),(0,(t,())),(0,letter(1,c-z.end-1))))
        if c>=z.begin:return "digit",z.form(c)
    T=w.encode((1,a,b,c),check=False)
    H=T[1][0]
    P=plus(H,1,0)
    pivot=w.bad_root(T[-1])
    i,j,h=T[-1]
    M=max(t,1)
    if pivot==2:
        h=raw.Lookup(T[:-1]).floor(2,h,True)
        j=plus((),1,M)
    if pivot==0:
        q=Root(D,M,h,j,1,(),w.degree(i))if h<P else Pivot(D,M,h,j)
    elif h<P:q=Compact(D,M,h,j)
    elif j<=H:q=Gate(D,M,h,raw.Lookup(T[:-1]).floor(1,j,True))
    else:
        k=w.degree(j)-1
        if h==H:q=Hot(D,M,k)
        else:
            e=h[1][2]if h[1][1]==1 else D
            q=mode(D,M,k,1,(),e,w.degree(h)if w.root(h)==2 else None)
    if pivot!=2:f=q.form()
    elif isinstance(q,Compact):f=q.limit.form()
    elif type(q)==Hot:f=q.upper().form()
    else:f=seam_tip(q)
    return ('user.'+type(q).__name__+('.limit' if pivot==2 else '')),f if t else trim(f)

@dataclass(frozen=True,order=True)
class Four:
    a:int
    b:int
    c:int
    def __post_init__(self):
        if type(self.c)is not int or not 1<=self.c<=self.maximum:
            raise ValueError(f'末位应为 1 至 {self.maximum}')
    @property
    def maximum(self):return end(self.a,self.b)
    @property
    def H(self):return Three(self.a,self.b).top
    @cached_property
    def output(self):
        a,b,c=self.a,self.b,self.c
        if c<=b+1:return "low",Row(a,b,c).form()
        if b<a:return "descent",Line((a,b),c).form()
        if b==a+1:return "tip",TipRow(a,c).form()
        if a==2:
            return "bare", ((),((0,B),(0,B),(0,B))) if c==8 else ((),((0,B),(0,B)),((1,B),(c-6,B)))
        if b<self.H:
            p=Paid(a,b,c)
            return "paid."+p.fam[0],p.f
        if b==self.H:return "ridge",RidgeLine(a,c).form()
        return high(a,b,c,b-self.H-1)
    @property
    def kind(self):return self.output[0]
    @property
    def status(self):
        if self.kind in ('paid.visible','paid.folded'):return "paid"
        if self.b==self.H+1 and self.kind.startswith("user."):return "zero"
        return "derived"
    def y(self):return 1,self.a,self.b,self.c
    def form(self):return self.output[1]
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    @classmethod
    def parse(cls,s):
        nums=s.strip().replace("，",",").split(",")
        if len(nums)==4 and nums[0]=='1':nums=nums[1:]
        if len(nums)!=3:raise ValueError('请输入 a,b,c 或 1,a,b,c，* 取本行末数上限')
        a,b=map(int,nums[:2])
        return cls(a,b,end(a,b) if nums[2].strip()=="*" else int(nums[2]))
    @classmethod
    def from_y(cls,y):
        if len(y)!=4 or y[0]!=1:return None
        try:return cls(*y[1:])
        except ValueError:return None
    @classmethod
    def from_form(cls,f):
        if not 2<=len(f)<=6 or f[0]:return None
        if not f[1]:a=1
        else:
            d,r=f[1][0][1]
            a=d+2+int(bool(r))
        q=locate_form(f,a)[0]
        if not q:return None
        low,hit=locate(a,q.b,f)
        return low if hit else None
    @classmethod
    def read(cls,bt,t):
        return cls.from_form(gr.encode(t,check=False))if bt else cls.from_y(t)

def locate(a,b,f):
    lo,hi=0,end(a,b)+1
    while lo+1<hi:
        j=(lo+hi)//2
        if Four(a,b,j).form()<=f:lo=j
        else:hi=j
    if not lo:return None,False
    v=Four(a,b,lo)
    return v,v.form()==f


def neighbors(bt,t):
    """返回本项两边同一第二数下最近的三、四位词，命中时只返回自身。"""
    if len(t)<(2 if bt else 3):return ()
    if bt:
        f=gr.encode(t,check=False)
        if not f[1]:a=1
        else:
            d,r=f[1][0][1]
            a=d+2+int(bool(r))
        anchor,hit=locate_form(f,a)
        if anchor is None:return (Three(a,1),)
        if hit:return (anchor,)
        lo,hit=locate(a,anchor.b,f)
        if hit:return (lo,)
    else:
        a,b=t[1:3]
        anchor=Three(a,b)
        if len(t)==3:return (anchor,)
        lo=Four(a,b,t[3])
        if len(t)==4:return (lo,)
    if lo is None:return anchor,Four(a,anchor.b,1)
    if lo.c<lo.maximum:return lo,Four(a,lo.b,lo.c+1)
    from experimental.three import total
    if lo.b<total(a):return lo,Three(a,lo.b+1)
    return (lo,)
