"""非增行表的端点和同胞极限。在一个复制区间的开头计算紧邻分界。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from experimental.flat_words import Flat,child,fissure
from full import weak_y as wy
from full.fan import Inconsistent


@dataclass(frozen=True)
class RowPoint:
    rows:tuple[tuple[int,...],...]
    tip:bool=False

    def __post_init__(self):
        Flat(self.rows)
        if self.tip and len(self.rows)>1 and self.rows[-2]==self.rows[-1]:
            raise ValueError("同胞极限只保留末行的一份")

    @lru_cache(maxsize=512)
    def at(self,bt):
        x=Flat(self.rows).at(bt)
        if self.tip:
            x+=(((len(x)-1,()),),) if bt else (x[-1]+1,)
        return x

    def y(self):return self.at(False)
    def bt(self):return self.at(True)

    def append(self,w):
        return RowPoint(self.rows+(w,))

    def limit(self):
        r=self.rows
        while len(r)>1 and r[-1]==r[-2]:r=r[:-1]
        return RowPoint(r,True)

    def next(self):
        if not self.tip:return self.append((0,))
        if len(self.rows)==1:return None
        return RowPoint(self.rows[:-1]+(self.rows[-1]+(0,),))


def initial(v):
    return RowPoint((v,))


def _emit(a,p,v,rows,n):
    if not rows or len(a)>=n:return
    w=rows[-1]
    i=fissure(v,w)
    x=w[i]
    z=w[:i+1]
    j=next(k for k,r in enumerate(rows) if r[:i+1]==z)
    h=next((k for k in range(j,len(rows)) if rows[k]==z),len(rows))
    _emit(a,p,v,rows[:j],n)
    if len(a)>=n:return
    if h>j:
        q=child(a,p,x)
        _emit(a,q,z,rows[:h],n)
    for _ in range(h,len(rows)):
        if len(a)>=n:return
        child(a,p,x)


def prefix(rows,n):
    a=[()]
    _emit(a,0,(),rows,n)
    return wy.decode(tuple(a))


def _largest(cap,ok):
    lo,hi=-1,cap+1
    while lo+1<hi:
        k=(lo+hi)//2
        if ok(k):lo=k
        else:hi=k
    return lo


def _probe(bt,t,head):
    last=head.rows[-1]
    if head.append(last).at(bt)<=t:return last
    ans=()
    maxlen=len(t) if not bt or len(t)<=len(head.rows)+1 else len(t[len(head.rows)+1])
    for _ in range(maxlen+1):
        def ok(k):
            w=ans+(k,)
            if w>last:return False
            q=head.append(w)
            x=q.bt() if bt else prefix(q.rows,len(t)+1)
            return x<=t
        k=_largest(ans[-1] if ans else last[0],ok)
        if k<0:return ans
        ans+=(k,)
    raise Inconsistent("非增行表的末行长度越界")


def locate(bt,t,v,*,verify=False):
    """t 为本侧以 v 为外次数的标准项。返回下界参数、上界参数或空、是否等号。"""
    z=initial(v)
    def done(a):
        b=a.next()
        if verify and (a.at(bt)>t or b and b.at(bt)<=t):
            raise Inconsistent("行表定位没有夹住输入")
        return a,b,a.at(bt)==t
    for _ in range(len(t)+1):
        if z.at(bt)==t:return done(z)
        u=z.limit()
        if t>=u.at(bt):return done(u)
        w=_probe(bt,t,z)
        if not w:return done(z)
        z=z.append(w)
    raise Inconsistent("超过输入给定的行数上限")
