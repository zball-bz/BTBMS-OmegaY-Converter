"""1 后跟一串不增的数，再写一位，完整的整数行及其反读。"""
from __future__ import annotations
from dataclasses import dataclass
from .three import Three,letter,total
from .isolated_three import Isolated
from full import grades as gr


def bound(v):
    if (not v or any(type(e)is not int or e<1 for e in v) or
        any(s<t for s,t in zip(v,v[1:]))):
        raise ValueError("需要一串不增的正整数")
    a=v[-1]
    return a if len(v)>1 and a==v[-2] else total(a)-a+v[0]


def leaf(i,t):
    return () if t==1 else ((0,letter(i,t-2)),)


@dataclass(frozen=True,order=True)
class Line:
    prefix:tuple[int,...]
    last:int

    def __post_init__(self):
        if type(self.last)is not int or not 1<=self.last<=self.maximum:
            raise ValueError(f"末数须在 1 至 {self.maximum}")
    @property
    def maximum(self):return bound(self.prefix)
    @property
    def a(self):return self.prefix[-1]
    @property
    def point(self):return total(self.a)-self.a+1

    def y(self):return (1,)+self.prefix+(self.last,)

    def form(self):
        v=self.prefix
        t=self.last
        m=len(v)
        if m==1:return Three(v[0],t).form()
        a=v[-1]
        head=((),)+tuple(leaf(i,h)for i,h in enumerate(v[:-1],1))
        if t<=a:return head+(leaf(m,a),leaf(m+1,t))
        if a==1:return head+((),((m,letter(m+1,t-2)),))
        if t==a+1:return head+(leaf(m,a),((m,gr.BARE),))
        if t<=self.point:
            return Isolated(tuple(i-2 for i in v[:-1]),Three(a,t)).form()
        j=t-self.point-1
        D=a-2
        tail=((m,letter(m+1,j)),)
        if j<=D:tail=((m,(D,())),)+tail
        return head+(((0,(D,())),),tail)

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    @classmethod
    def from_y(cls,y):
        if len(y)<3 or y[0]!=1:raise ValueError("至少三位，从 1 开始")
        return cls(tuple(y[1:-1]),y[-1])

    @staticmethod
    def locate_form(v,f):
        """该行中位于输入之前或等于输入的最后一个点及等号。"""
        lo,hi=0,bound(v)+1
        while hi>lo+1:
            k=(lo+hi)//2
            if Line(v,k).form()<=f:lo=k
            else:hi=k
        if not lo:return None,False
        q=Line(v,lo)
        return q,q.form()==f

    @classmethod
    def from_form(cls,f):
        if not f or f[0]:return None
        for m in (len(f)-2,len(f)-1):
            if m<1:continue
            v=tuple(1 if not c else c[0][1][0]+2+int(bool(c[0][1][1]))
                    for c in f[1:m+1])
            if any(f[i]!=leaf(i,t)for i,t in enumerate(v[:-1],1)):continue
            try:q,hit=cls.locate_form(v,f)
            except ValueError:continue
            if hit:return q
        return None

    @classmethod
    def read(cls,bt,t):
        if bt:return cls.from_form(gr.encode(t,check=False))
        try:return cls.from_y(t)
        except ValueError:return None

    @classmethod
    def parse(cls,s):
        w=s.strip().replace("，",",").split(",")
        if len(w)<3 or w[0].strip()!="1":raise ValueError("请写带起首 1 的完整词，末数可用 *")
        v=tuple(map(int,w[1:-1]))
        return cls(v,bound(v)if w[-1].strip()=="*" else int(w[-1]))

