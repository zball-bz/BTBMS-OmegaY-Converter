"""带孤立标叶的对角点。见 dormant_diagonal.md。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from . import cnf_upper as cn
from .dormant import pair
from .strong_anchors import K,I


def mark(y,d,r,*,last=False):
    """在每个保留点（可指定含最末点）后面直接接 r 枚 H 叶。"""
    a=wy.encode(y)
    b=[]
    for i,c in enumerate(a):
        p=len(b)
        f=[]
        for h in c:
            new=tuple((0,q*(r+1),e) for q,e in wy.pairs(h))+(wy.END,) if h else ()
            f.append(new)
            f.extend([()] * r)
        b.append(tuple(f))
        if last or i+1<len(a):
            for j in range(r):b.append(tuple(f)+(wy.extend((),p,d+1),)+((),)*j)
    return wy.decode(tuple(b))


def unmark(y,d,r,*,last=False):
    if not y:return ()
    z=y[::r+1]
    if mark(z,d,r,last=last)!=y:raise ValueError("不是统一的标记串")
    return z


def add(bt,d,r,*,last=False):
    """把 r 枚标列放在每个普通外列后，附高按可见栈重号。"""
    b=[]
    for i,c in enumerate(bt):
        p=len(b)
        def ren(f):
            return tuple(tuple((q*(r+1) if q<=i else q+p-i,ren(h))for q,h in col)for col in f)
        b.extend(ren((c,)))
        if last or i+1<len(bt):
            for j in range(r):
                x=len(b)
                b.append(((p,K(x,x)*d+I(x)),))
    return tuple(b)


@dataclass(frozen=True,order=True)
class Tag:
    d:int
    r:int
    levels:tuple

    def __post_init__(self):
        if type(self.d)is not int or self.d<0 or type(self.r)is not int or self.r<1:raise ValueError("标档为自然数，重复数为正")
        cn._valid(self.levels)
        if self.levels and self.levels[0]>self.d:
            raise ValueError("普通次数须低于标叶的次数")

    def y(self):
        return mark(cn.y_diagonal(self.levels),self.d,self.r) if self.levels else pair(self.d,self.r)[0]
    def bt(self):
        return add(cn.left(self.levels),self.d,self.r) if self.levels else pair(self.d,self.r)[1]

    def next(self):
        return Tag(self.d,self.r,self.levels+(0,))

    def at(self,bt):
        return self.bt() if bt else self.y()


def number(bt,t):
    if len(t)<2:return None
    if not bt:
        if t[1]<3:return None
        d=t[1]-3
        if len(t)>2 and t[2]>t[1]:return None
        i=1
        while i<len(t) and t[i]==d+3:i+=1
        return d,i-1
    if t[0] or len(t[1])!=1:return None
    _,h=t[1][0]
    if not h:return None
    d=len(h)-1
    i=1
    while i<len(t) and t[i]==((0,K(i,i)*d+I(i)),):i+=1
    if i==1 or i<len(t) and t[i] and t[i][0][0]:return None
    return d,i-1


def locate(bt,t,*,verify=False):
    """在同值串和下一同值串之间找最大下界，t 已标准。"""
    z=number(bt,t)
    if z is None:return None
    d,r=z
    if bt:
        if len(t)<=r+1:v=()
        else:
            x=r+1
            out=[]
            for p,h in t[x]:
                if p!=0:raise ValueError("同值段后的首付款父不是空根")
                i=0
                while i<len(h) and h[i]==K(x,x)[0]:i+=1
                if i==len(h):out.append(i)
                else:out.append(i+1);break
            v=tuple(out)
    else:
        cols=wy.encode(t,check=False)
        v=()
        i=0
        while i+r+1<len(t):
            j=i+r+1
            if any(cols[k]!=cols[i]+(wy.extend((),i,d+1),)+((),)*(k-1-i) for k in range(i+1,j)):
                break
            u=cols[j]
            h=u[i]
            if not h or len(h)!=2 or wy.root(h)!=i:break
            if u!=cols[i]+(h,)+((),)*r:raise ArithmeticError("同值标记后的单对付款不合")
            v+=(wy.degree(h),)
            i=j
    q=Tag(d,r,v)
    exact=(q.at(bt)==t)
    if verify and not q.at(bt)<=t<q.next().at(bt):raise ArithmeticError("标记区间不含输入")
    return q,exact

