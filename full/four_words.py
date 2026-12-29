"""所有标准 1,a,b,c 的下段 1≤c≤b+1。算法不展开双列。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.descending_row import Line
from experimental.direct_user import Visit,seal
from experimental.three import Three,total,letter,locate_form
from experimental.tip_row import TipRow
from . import grades as gr
from .third_repeat import Equal
from .lower_row import Bundle

@dataclass(frozen=True,order=True)
class Row:
    a:int
    b:int
    c:int
    def __post_init__(self):
        _=self.base
        if type(self.c)is not int or not 1<=self.c<=self.end:
            raise ValueError(f"末位不在本段 1…{self.end}")
    @property
    def base(self):return Three(self.a,self.b)
    @property
    def end(self):return self.b+int(self.a!=self.b)
    @property
    def D(self):return self.a-2
    @property
    def H(self):return self.base.top
    def form(self):
        a,b,c=self.a,self.b,self.c
        if b<=a:return Line((a,b),c).form()
        if b==a+1:return TipRow(a,c).form()
        if b<=self.H:
            if c==b+1:return Equal(a,b,0).form()
            return Bundle(a,(b,),c).form() if c<=a+1 else Bundle(a,(b,c)).form()
        f=self.base.form()
        if c==b+1:return f+(((1,gr.BARE),),)
        if c==1:return f+((),)
        if c<=a:return f+(((0,letter(2,c-2)),),)
        if c>self.H:return f+(seal(self.D,c-self.H-1,0,2),)
        t=b-self.H-1
        if c==a+1:return f+(((0,(self.D,())),),seal(self.D,t,2,3),((2,gr.BARE),))
        return Visit(a,t,c).form()
    def y(self):return 1,self.a,self.b,self.c
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    @classmethod
    def from_y(cls,t):
        if len(t)!=4 or t[0]!=1:return None
        try:return cls(*t[1:])
        except ValueError:return None
    @classmethod
    def from_form(cls,f):
        if not 3<=len(f)<=5 or f[0]:return None
        if not f[1]:a=1
        else:
            d,h=f[1][0][1]
            a=d+2+int(bool(h))
        b=locate_form(f,a)[0]
        if not b:return None
        y,hit=surround(a,b.b,f)
        return y if hit else None
    @classmethod
    def read(cls,bt,t):return cls.from_form(gr.encode(t,check=False)) if bt else cls.from_y(t)
    @classmethod
    def parse(cls,s):
        parts=s.strip().replace("，",",").split(",")
        if len(parts)==4 and parts[0]=="1":parts=parts[1:]
        if len(parts)!=3:raise ValueError("请输入 a,b,c 或 1,a,b,c，* 表示本段的右端点")
        a,b=map(int,parts[:2])
        return cls(a,b,b+int(a!=b)if parts[2].strip()=="*"else int(parts[2]))

def surround(a,b,f):
    lo,hi=0,b+int(a!=b)+1
    while lo+1<hi:
        i=(lo+hi)//2
        if Row(a,b,i).form()<=f:lo=i
        else:hi=i
    if not lo:return None,False
    t=Row(a,b,lo)
    return t,t.form()==f

