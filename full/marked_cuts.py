"""任意公共头以后的分档标记、末裸同胞和各自的直接极限。"""
from __future__ import annotations

from dataclasses import dataclass,replace
from functools import lru_cache
from experimental import mixed_marks as mixed, prefix_marks as pref, bare_marks as bare
from experimental import cnf_upper as cn
from .fan import Inconsistent


@dataclass(frozen=True)
class Cut:
    prefix: tuple[int,...]
    marks: tuple[int,...]
    tail: tuple[int,...]=()
    bare: int=0
    tip: bool=False

    def __post_init__(self):
        cn._valid(self.prefix)
        cn._valid(self.marks+self.tail)
        if self.bare<0 or self.bare and self.tail:raise ValueError("末裸数或普通尾部不合法")
        if not self.bare and not self.marks: raise ValueError("缺少标叶")
        if self.marks and self.prefix and self.prefix[-1]<=self.marks[0]:raise ValueError("首档须严格低于头部末次")
        if self.tip and (self.bare>1 or self.tail or (not self.bare and len(self.marks)>1 and self.marks[-1]==self.marks[-2])):
            raise ValueError("取同胞极限只保留末档的第一枚")

    def body(self):
        if self.bare:
            return bare.Bare(self.prefix,self.marks,self.bare)
        if self.prefix:
            return pref.Tag(self.prefix,self.marks,self.tail)
        return mixed.Tag(self.marks,self.tail)

    @lru_cache(maxsize=1536)
    def at(self,bt):
        if not bt and not self.tail:
            z=cn.y_diagonal(self.prefix+(0,))
            t=z[:-1]+tuple(z[-1]+1+d for d in self.marks)+(z[-1],)*self.bare
        else:t=self.body().at(bt)
        if self.tip:t=t+((((len(t)-1,()),),)if bt else (t[-1]+1,))
        return t

    def bt(self):return self.at(True)
    def y(self):return self.at(False)

    def change(self,h):
        return replace(self,marks=self.marks+(h,))

    def limit(self):
        if self.bare:return replace(self,bare=1,tip=True)
        ds=self.marks
        while len(ds)>1 and ds[-1]==ds[-2]:ds=ds[:-1]
        return replace(self,marks=ds,tip=True)


def start(v):
    if not v:raise ValueError("空对角串另行处理")
    return Cut(v[:-1],(v[-1]-1,)) if v[-1] else Cut(v[:-1],(),bare=1)


def _max(cap,pred):
    a,b=-1,cap+1
    while a+1<b:
        i=(a+b)//2
        if pred(i):a=i
        else:b=i
    return a


def _bare(bt,t,z):
    if t>=z.limit().at(bt):return z.limit()
    n=len(z.marks)+1+(0 if bt else len(z.prefix))
    b=z.at(bt)[n]
    i=n+1
    if bt:
        while i<len(t) and t[i]==bare.row(i,z.prefix,-1):i+=1
    else:
        while i<len(t) and t[i]==b:i+=1
    return replace(z,bare=i-n)


def _find(bt,t,z):
    if t>=z.limit().at(bt):return z.limit(),None
    if z.bare:
        b=_bare(bt,t,z)
        return b,replace(b,bare=b.bare+1)
    while True:
        if t==z.at(bt):return z,replace(z,bare=1)
        cap=z.marks[-1]
        m=_max(cap,lambda j:z.change(j).at(bt)<=t)
        if m<0:
            use=replace(z,bare=1)
            if t<use.at(bt):return z,use
            b=_bare(bt,t,use)
            if not b.tip:return b,replace(b,bare=b.bare+1)
            v=(0,)
            lead=b
            break
        h=z.change(m)
        if t<h.limit().at(bt):
            if not h.at(bt)<=t:raise Inconsistent("分档首数选择错误")
            z=h
            if len(z.marks)>=len(t):raise Inconsistent("仍未遇到末档")
            continue
        v=(m+1,)
        lead=h.limit()
        break

    maxlen=len(t[len(z.marks)+1]) if bt and len(t)>len(z.marks)+1 else len(t)
    while len(v)<=maxlen+1:
        lo=replace(z,tail=v+(0,))
        if t<lo.at(bt):return lead,lo
        k=_max(v[-1],lambda j:replace(z,tail=v+(j,)).at(bt)<=t)
        v+=(k,)
        lead=replace(z,tail=v)
    raise Inconsistent("未找到普通尾的终点")


def locate(bt,t,v,*,verify=False):
    z=start(v)
    a,b=_find(bt,t,z)
    if verify and (t<a.at(bt) or b is not None and t>=b.at(bt)):
        raise Inconsistent("分档区间没有夹住输入")
    return a,b,a.at(bt)==t
