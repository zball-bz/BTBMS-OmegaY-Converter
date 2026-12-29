"""全部合法 (1,a,a+1,c) 的整数算法，可不展开身高。"""
from dataclasses import dataclass
from experimental.repeated_tip import After,Repeat,gr,B
from experimental.tip_again import Tip
from experimental.three import Three,letter
from experimental.spine import Spine,Event,Block


def maximum(a):
    if type(a)is not int or a<2:raise ValueError("a 必须不小于 2")
    return 4 if a==2 else 2*a+1


@dataclass(frozen=True,order=True)
class TipRow:
    a:int
    c:int

    def __post_init__(self):
        if type(self.c)is not int or not 1<=self.c<=maximum(self.a):
            raise ValueError("c 越过四位词的范围")

    def y(self):return 1,self.a,self.a+1,self.c

    def table(self):
        from full import weak_y as w
        return w.encode(self.y(),check=False)

    def form(self):
        a,c=self.a,self.c
        d=a-3
        if a==2 or c<=2:
            return Three(a,a+1).form()+((((c-2,B),)if c>=2 else ()),)
        if c<=a:return Tip(d,c-2).form()
        if c==a+1:return Repeat(d,1).form()
        if c==a+2:return After(d).form()
        return Spine((Event(d+1,Block(0,(),0)),Event(c-a-3))).form()

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read_form(cls,f):
        if len(f)not in (3,4)or f[0]or not f[1]:return None
        d,t=f[1][0][1]
        a=d+3 if t else 2
        u,v=locate_form(f,a)
        return u if v else None

def locate_form(f,a):
    lo,hi=0,maximum(a)+1
    while lo+1<hi:
        k=(lo+hi)//2
        if TipRow(a,k).form()<=f:lo=k
        else:hi=k
    if not lo:return None,False
    u=TipRow(a,lo)
    return u,u.form()==f

