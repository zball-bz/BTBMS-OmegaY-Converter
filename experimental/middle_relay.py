"""正末次复制以后，第二串收尾给早一步的全额位置。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import weak_y as w, grades as gr
from experimental import cnf_upper as cn
from low.native_bt import bt_step


def one(i,d):return w.extend((),i,d)

def letters(x,b,a,d,head,inner):
    # x 为宿主，b 为实收父，a 是 K 内的早号。
    K=(d,(((x,gr.BARE),(a,gr.BARE)),))
    return tuple((b,(e,()))for e in head)+((b,K),)+tuple((b,(e,()))for e in ((d,)if d else())+inner)


@dataclass(frozen=True,order=True)
class Middle:
    levels: tuple[int,...]
    copies: int
    inner: tuple[int,...]
    stop: int

    def __post_init__(self):
        cn._valid(self.levels);cn._valid(self.inner)
        if not self.levels or not self.levels[-1] or not self.inner or self.inner[0]>self.d:
            raise ValueError("要求非空的正末次主串，以及不越过主串末次减一的非空次串")
        if type(self.copies)is not int or type(self.stop)is not int or not (self.copies>=1 and 0<=self.stop<=self.copies):
            raise ValueError("末位置不得晚于最后的完整主点")

    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.head)
    @property
    def q(self):return self.p+self.copies
    @property
    def end(self):return self.p+self.stop
    @property
    def span(self):return self.copies+1-self.stop
    @property
    def width(self):return self.span+len(self.inner)
    @property
    def D(self):return (self.d+1,())
    def V(self,x,b):return letters(x,b,b,self.d,self.head,self.inner)
    def first(self,x):
        return tuple((x-1,(k,()))for k in self.levels)
    def table(self):
        j=self.q
        head=tuple(one(i,k)for i,k in enumerate(self.head))
        H=one(self.p,self.d+1)
        top=(H,)*(self.copies+1)
        last=(H,)*(self.stop+1)+tuple(w.extend(H,i,self.d)for i in range(self.end+1,j+1))
        tail=tuple(w.extend(H,j+i,k)for i,k in enumerate(self.inner,1))
        a=head+top+tail
        return tuple(a[:i]for i in range(len(a)))+(head+last+tail,)
    def form(self):
        x=self.copies+1
        return ((),)+tuple(self.first(i)for i in range(1,x))+(self.V(x,x-1)+((self.stop,gr.BARE),),)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def branch(self,l):
        if type(l)is not int or l<0:raise ValueError("支号要求自然数")
        b=list(self.form()[:-1])
        for _ in range(l):
            x=len(b)
            b.append(self.V(x,x-1)+(((self.stop-1,self.D),)if self.stop else ()))
            for __ in range(self.span-1):b.append(self.first(len(b)))
        return tuple(b)

def identify(bt,t):
    t=tuple(t)
    if bt:
        f=gr.encode(t,check=False)
        if len(f)<3 or not f[1]or len(f[-1])<3 or f[-1][-1][1]!=gr.BARE:raise ValueError("首列或末列形状不符")
        s=f[-1][-1][0]
        r=len(f)-2
        levels=tuple(h[0]for _,h in f[1])
        u=len(levels)+int(levels[-1]>1)
        inner=tuple(h[0]for p,h in f[-1][u:-1])
    else:
        a=w.encode(t)
        if len(a)<4 or len(a[-1][-1])!=3:raise ValueError("末格形状不符")
        _,p,e=a[-1][-1][0]
        H=one(p,e)
        q=next((i for i in reversed(range(p,len(a)-2))if a[-2][i]==H),-1)
        z=next((i for i in reversed(range(p,q+1))if a[-1][i]==H),-1)
        if z<p:raise ValueError("没有共同的原行")
        r,s=q-p,z-p
        levels=tuple(w.degree(h)for h in a[-1][:p])+(e,)
        inner=tuple(w.degree(h)for h in a[-1][q+1:])
    v=Middle(levels,r,inner,s)
    if v.at(bt)!=t:raise ValueError("只接受完整的中间收尾式")
    return v


def to_y(b):return identify(True,b).y()
def to_bt(y):return identify(False,y).bt()

def adjacent(bt,obj,point):
    """在固定复制段内，同时定位正末次的负号、中间号及全正号，返回 (左端或空，右端或空)。"""
    from experimental.relay_rows import Relay
    levels,r=point.levels,point.copies
    if not levels or levels[-1]<1 or r<1:return None,None
    d=levels[-1]-1
    x=tuple(obj)
    def test(row,s):
        return Relay(levels,r,row,False) if s<0 else Middle(levels,r,row,s)
    best=None
    row=()
    limit=len(x[r+1]) if bt and len(x)>r+1 else len(x)
    while len(row)<=limit:
        hi=(row[-1]if row else d)+1
        lo=-1
        while lo+1<hi:
            k=(lo+hi)//2
            if test(row+(k,),-int(bool(k))).at(bt)<=x:lo=k
            else:hi=k
        if lo<0:
            return best,test(row+(0,),0)
        row+=(lo,)
        a,b=-int(bool(lo)),r+1
        while a+1<b:
            j=(a+b)//2
            if test(row,j).at(bt)<=x:a=j
            else:b=j
        best=test(row,a)
        if x==best.at(bt):return best,None
        if a<r:return best,test(row,a+1)
    raise ValueError('输入不在给定次数复制区间内')


def locate_middle(bt,t,point):
    p,_=adjacent(bt,t,point)
    return p,p is not None and p.at(bt)==tuple(t)
