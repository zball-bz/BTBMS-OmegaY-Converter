"""同一首根和高点下的多次最低本名要求。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.tip_again import G,gr,w,B,one

def run_of_blocks(d,p,counts):
    data=[]
    for t in counts:
        g=p+len(data)+1
        c=gr._move((G(d,0),),lambda i:g if i else p)
        data.extend(c)
        data.extend(((g,(d,(((x,B),(p,B)),))),)for x in range(g+1,g+1+t))
    return tuple(data)


@dataclass(frozen=True)
class Repeat:
    d:int
    r:int

    def __post_init__(self):
        if type(self.d)is not int or type(self.r)is not int or self.d<0 or self.r<1:
            raise ValueError("要求 d≥0 且 r≥1")

    def y(self):
        return (1,self.d+3)+(self.d+4,)*(self.r+1)

    def table(self):
        return ((),(one(0,self.d+1),))+tuple((one(0,0),one(0,0))+((),)*j for j in range(self.r+1))

    def form(self):
        return ((),)+run_of_blocks(self.d,0,(self.r,))+(((1,B),),)

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read_table(cls,a):
        if len(a)<4 or not a[1][0]:return None
        try:q=cls(w.degree(a[1][0])-1,len(a)-3)
        except ValueError:return None
        return q if q.table()==a else None
    @classmethod
    def read_form(cls,f):
        if len(f)<4 or not f[1]:return None
        try:q=cls(f[1][0][1][0],len(f)-3)
        except ValueError:return None
        return q if q.form()==f else None

    def code(self,n):
        return ((),)+run_of_blocks(self.d,0,(self.r,)*(n+1))

    def raw(self,n):
        return (1,)+((self.d+3,)+(self.d+4,)*self.r)*(n+1)


@dataclass(frozen=True)
class After:
    d:int

    def __post_init__(self):
        if type(self.d)is not int or self.d<0:raise ValueError("要求 d≥0")

    def y(self):return 1,self.d+3,self.d+4,self.d+5

    def table(self):return ((),(one(0,self.d+1),),(one(0,0),)*2,(one(0,0),)*3)

    def form(self):
        return ((),)+run_of_blocks(self.d,0,(1,))+(((2,B),),)

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    @classmethod
    def read_table(cls,a):
        if len(a)!=4 or not a[1][0]:return None
        try:q=cls(w.degree(a[1][0])-1)
        except ValueError:return None
        return q if q.table()==a else None

    @classmethod
    def read_form(cls,f):
        if len(f)!=4 or not f[1]:return None
        q=cls(f[1][0][1][0])
        return q if q.form()==f else None

