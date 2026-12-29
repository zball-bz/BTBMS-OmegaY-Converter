"""活动分界的中间返回，适用于首活动列和其次串段。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as w, grades as gr
from low.native_bt import bt_step
from experimental.active_points import Active
from experimental import cnf_upper as cn
try:from .middle_relay import letters,one
except ImportError:from middle_relay import letters,one


@dataclass(frozen=True,order=True)
class Joint:
    levels:tuple[int,...]
    copies:int
    grade:int
    inner:tuple[int,...]
    stop:int

    def __post_init__(self):
        Active(self.levels,self.copies,self.grade)
        cn._valid(self.inner)
        if not type(self.stop)is int or not 0<=self.stop<self.copies:raise ValueError("需要中间位置")
        if self.inner and (self.inner[0]>self.grade or self.grade>=self.d):raise ValueError("次串非空时须低于最高档")

    @property
    def d(self):return self.levels[-1]-1
    @property
    def degree(self):return self.grade
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.levels)
    @property
    def q(self):return self.p+self.copies
    @property
    def end(self):return self.p+self.stop
    @property
    def span(self):return self.copies+1-self.stop
    @property
    def width(self):return self.span+len(self.inner)+1
    @property
    def D(self):return self.d+1,()
    def first(self,x):return tuple((x-1,(e,())) for e in self.levels)
    def V(self,x,b):
        v=letters(x,b,b,self.d,self.head,self.inner)
        a=len(self.levels)
        return v[:a]+((b,(self.grade,())),)+v[a+1:]
    def form(self):
        x=self.copies+1
        return ((),)+tuple(self.first(i)for i in range(1,x))+(self.V(x,x-1)+((self.stop,gr.BARE),),)
    def branch(self,l):
        b=list(self.form()[:-1])
        for _ in range(l):
            x=len(b)
            b.append(self.V(x,x-1)+(((self.stop-1,self.D),)if self.stop else ()))
            for i in range(self.span-1):b.append(self.first(len(b)))
        return tuple(b)
    def table(self):
        p=self.p;q=self.q
        E=one(p,self.d+1)
        L=one(0,0)
        h=(L,)+tuple(one(i,k)for i,k in enumerate(self.head,1))
        u=lambda i,j:w.extend(E,i,j)
        G=h+(E,)*(self.copies+1)
        middle=h+(one(p,self.d),)+tuple(u(i,self.d)for i in range(p+1,q))
        raw=u(q,self.grade+1) if self.grade<self.d else E
        late=tuple(w.extend(raw,q+i+1,e)for i,e in enumerate(self.inner,1))
        ref=middle+(raw,L)+late
        final=h+(E,)*(self.stop+1)+tuple(u(i,self.d)for i in range(self.end+1,q))+(u(q,self.grade),L)+late
        return tuple(G[:i]for i in range(len(G)+1))+tuple(ref[:i]for i in range(len(G)+1,len(ref)))+(final,)
    def raw(self):return w.decode(self.table(),check=True)
    def y(self):
        base=Active(self.levels,self.copies,self.grade)
        return base.y()[:-len(base.raw())+1]+self.raw()[1:]
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()


def identify(bt,t,point=None):
    from full.calibrated import locate
    t=tuple(t)
    if point is None:
        point,hit=locate(bt,t,check=False)
        if hit:raise ValueError("复制端点")
    L=point.levels
    r=point.copies
    if not r or not L or L[-1]<2:raise ValueError("没有正活动档")
    d=L[-1]-1
    if bt:
        if len(t)!=r+2 or len(t[-1])<len(L)+2:raise ValueError("末列形状不对")
        k=len(t[-1][len(L)][1])
        s=t[-1][-1][0]
        row=tuple(len(h)for _,h in t[-1][len(L)+1:-1])
    else:
        base=Active(L,r,d).y();u=len(base)
        if len(t)<u or t[:u-1]!=base[:-1]:raise ValueError("活动前缀不合")
        div,rem=divmod(base[-1]-t[u-1],r+1)
        k=d-div
        if len(t)==u:
            s=r-rem;row=()
        else:
            if rem or not 1<=k<d:raise ValueError("首活动级数不合")
            a=w.encode(Active(L,r,k).raw()+t[u:],check=False)
            p=len(L);q=p+r
            last=a[-1]
            s=-1
            while s+1<r and last[p+s+1]==one(p,d+1):s+=1
            row=tuple(w.degree(h)for h in last[q+2:])
    v=Joint(L,r,k,row,s)
    if v.at(bt)!=t:raise ValueError("不是此族的中间收尾")
    return v


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def adjacent(bt,t,point):
    """在正活动主次数和较低活动次数的附串中取左、右端，不进入最高次上的第二串。"""
    from experimental.subrelay import Cascade,Crest
    L=point.levels;r=point.copies
    if not r or not L or L[-1]<2:return None,None
    x=tuple(t);d=L[-1]-1
    def main(k):return Joint(L,r,k,(),0)
    a,b=0,d+1
    while a+1<b:
        c=(a+b)//2
        if main(c).at(bt)<=x:a=c
        else:b=c
    k=a
    if not k:return None,main(1)
    def entry(row,s):
        if s<0:return Cascade(L,r,k,row,False)
        if s<r:return Joint(L,r,k,row,s)
        return Cascade(L,r,k,row)if row else Active(L,r,k)
    if k<d and Crest(L,r,k).at(bt)<=x:
        v=Crest(L,r,k)
        return v,None if v.at(bt)==x else main(k+1)
    row=()
    limit=len(t[r+1])if bt and len(t)>r+1 else len(t)
    while len(row)<=limit:
        a,b=(-1 if row and row[-1] else 0),r+1
        while a+1<b:
            s=(a+b)//2
            if entry(row,s).at(bt)<=x:a=s
            else:b=s
        v=entry(row,a)
        if x==v.at(bt):return v,None
        if a<r:return v,entry(row,a+1)
        if k==d:return v,None
        a,b=-1,1+(row[-1]if row else k)
        while a+1<b:
            i=(a+b)//2
            if entry(row+(i,),-int(bool(i))).at(bt)<=x:a=i
            else:b=i
        if a<0:return v,entry(row+(0,),0)
        row+=(a,)
    raise ValueError("给定的复制段与输入不合")
