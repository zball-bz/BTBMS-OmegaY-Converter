"""四位词 1,a,a+1,b 的候选中段。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.fork_series import G,gr,w,one,B,Block,letter

@dataclass(frozen=True)
class Tip:
    d:int
    e:int

    def __post_init__(self):
        if type(self.d)is not int or type(self.e)is not int or not 1<=self.e<=self.d+1:
            raise ValueError("需要 d≥0 且 1≤e≤d+1")
    def y(self):
        return 1,self.d+3,self.d+4,self.e+2
    def form(self):
        return ((),G(self.d,0),((1,letter(2,self.e)),))
    def table(self):return w.encode(self.y(),check=False)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def label(self):return f'{self.d},{self.e}'

    @classmethod
    def read_table(cls,a):
        if len(a)!=4 or not a[1][0]or not a[3][0]:return None
        try:v=cls(w.degree(a[1][0])-1,w.degree(a[3][0]))
        except ValueError:return None
        return v if v.table()==a else None
    @classmethod
    def read_form(cls,f):
        if len(f)!=3 or not f[1] or not f[2]:return None
        try:v=cls(f[1][0][1][0],f[2][0][1][0]+1)
        except ValueError:return None
        return v if v.form()==f else None


from experimental.early_prices import V,pure,cn


@dataclass(frozen=True)
class TipPath:
    d:int
    fee:tuple[int,...]
    m:int=0
    r:int=0

    def __post_init__(self):
        if not self.fee:raise ValueError('需非空纯次数串')
        cn._valid((self.d,)+self.fee)
        if type(self.m)is not int or self.m<0 or type(self.r)is not int or not 0<=self.r<=self.d or self.m==0 and self.r:
            raise ValueError('高点数或末次不合法')

    @property
    def head(self):
        return ()

    @property
    def positive(self):
        return self.fee[-1]>0

    def rows(self,p):
        f=[G(self.d,p)]
        for k in range(1,self.m+1):
            r=self.d if k!=self.m else self.r
            f.append(pure(p+k,self.fee)+V(self.d,r,p+k+1,p)+((p,B),))
        if not self.m:f.append(pure(p+1,self.fee)+((p+1,B),))
        return tuple(f)

    def form(self):return ((),)+self.rows(0)

    def table(self):
        a=[()]
        for e in self.fee:
            p=len(a)-1
            base=a[-1]
            a.extend([base+(one(p,self.d+1),),base+(one(p,0),)*2,base+(one(p,e),(),())])
        p=len(a)-1
        P=a[-1]
        H=one(p,self.d+1)
        if not self.m:
            a.extend([P+(H,),P+(one(p,0),)*2])
        else:
            mu=one(p-3,self.fee[-1])
            a.extend(P+(H,)+(mu,)*j for j in range(self.m))
            a.append(P+(one(p,self.r+1),)+(mu,)*self.m)
        return tuple(a)

    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def label(self):return str(self.d)+'/'+','.join(map(str,self.fee))+('/'+str(self.m)+','+str(self.r)if self.m else '')
    def branch(self,m):
        if self.m or not m:raise ValueError("限末普通列的正支")
        return TipPath(self.d,self.fee,m,self.d)


    @classmethod
    def parse(cls,text):
        head,fees,*m=text.replace('，',',').split('/')
        t=tuple(map(int,fees.split(',')))
        return cls(int(head),t,*map(int,m[0].split(',')))if len(m)==1 else cls(int(head),t)if not m else cls(-1,t)

    @classmethod
    def read_table(cls,a):
        if len(a)<6 or not a[1][0]:return None
        d=w.degree(a[1][0])-1
        p=0
        t=[]
        while p+3<len(a) and a[p+2][p:]==(one(p,0),)*2 and a[p+3][p] and not any(a[p+3][p+1:]):
            t.append(w.degree(a[p+3][p]))
            p+=3
        if not t or p+2>=len(a):return None
        m=len(a)-p-2
        if not a[-1][p]:return None
        r=w.degree(a[-1][p])-1
        if r<0:m=r=0
        try:v=cls(d,tuple(t),m,r)
        except ValueError:return None
        return v if v.table()==a else None

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or not f[1] or not f[2] or not f[-1] or f[-1][-1][1]!=B:return None
        d=f[1][0][1][0]
        if f[-1][-1][0]:
            t=tuple(k for p,(k,_)in f[2][:-1])
            m=r=0
        else:
            if len(f[-1])<2:return None
            m=len(f)-2
            t=tuple(k for p,(k,_)in f[2]if p)
            r=0 if f[-1][-2][1][1]else f[-1][-2][1][0]
        try:v=cls(d,t,m,r)
        except ValueError:return None
        return v if v.form()==f else None

