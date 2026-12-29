"""最高复制点的等值叶，以及紧随它的一格。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import weak_y as w, raw_steps as raw, grades as gr
from full.embedding import bt_standard
from low.native_bt import show_bt,bt_step,reachable
from experimental import copies,cnf_upper as cn, ridge, fork_prefix as fp
from experimental.fork_rows_cover import write,o
from experimental.fan import bare,plus
B=bare


def J(d,x):return d,(((x,B),),)
def K(d,x,t):return d,(((x,B),(t,B)),)


@dataclass(frozen=True)
class Leaf:
    levels:tuple[int,...]
    r:int
    m:int=1
    def __post_init__(self):
        copies.point(self.levels,self.r)
        if type(self.m)is not int or self.m<0:raise ValueError('叶数或限位越界')
    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.head)
    @property
    def q(self):return self.r+self.p
    @property
    def t(self):return self.r-1
    def table(self):
        h=plus((),0,self.d+1)
        a=tuple((h,)*i for i in range(self.r+1))
        a+=tuple((h,)*(self.r+1)+((),)*i for i in range(max(1,self.m)))
        y=fp.at_y(a,self.head)
        if not self.m:y+=((plus((),0,0),)*len(y),)
        return y
    def form(self):
        h=(self.d+1,())
        a=((),)+tuple(((i,h),)for i in range(self.t))
        for x in range(self.r,self.r+(self.m or 2)):
            z=x-1 if x==self.r else self.r
            a+=(((z,K(self.d,x,self.t)),(z,J(self.d,x))),)
        a=fp.at_bt(a,self.head)
        if not self.m:a+=(((self.r+1,B),),)
        return a
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def branch(self,n):return gr.step(self.form(),n)
    def label(self):return repr(self)
    def limit(self):return Leaf(self.levels,self.r,0)


def identify(bt,t):
    t=tuple(t)
    if bt:
        a=gr.encode(t);L=cn.bt_height(t,check=False)
        r=next((i for i,c in enumerate(a) if any(u for p,(d,u) in c)),-1)
        if r<1 or len(a)<=r:raise ValueError('没有规定主位')
        m=0 if a[-1]==((r+1,B),)else len(a)-r
    else:
        a=w.encode(t)
        if len(a)<3:raise ValueError('列数不足')
        p=next((i for i in range(1,len(a)-1)if a[i+1][i] and a[i+1][i][0][1]<i),-1)-1
        if p<0:raise ValueError('无共同最高根')
        L=tuple(w.degree(h)for h in a[p+1])
        if t[-1]==t[-2]+1:
            m=0;r=len(t)-p-3
        else:
            m=next(i for i in range(1,len(t))if t[-i-1]!=t[-1])
            r=len(t)-p-m-1
    v=Leaf(L,r,m)
    if v.at(bt)!=t:raise ValueError('不在指定的同值叶段')
    return v


def to_y(b):return identify(True,b).y()
def to_bt(y):return identify(False,y).bt()


def test(D=3,R=4,N=5):
    st=Counter()
    for d in range(D+1):
        for r in range(1,R+1):
            for P in [(),(d+1,), (d+2,d+1)]:
                for m in range(N+1):
                    v=Leaf(P+(d+1,),r,m)
                    try:
                        assert bt_standard(v.bt()) and w.standard(v.y())
                        assert identify(True,v.bt())==identify(False,v.y())==v
                        st['pairs']+=1
                        if m:continue
                        for j in range(4):
                            assert raw.step(v.table(),j)==Leaf(v.levels,r,j+1).table()
                            assert v.branch(j)==Leaf(v.levels,r,j+2).form()
                            assert gr.decode(v.branch(j))==bt_step(v.bt(),j)
                            st['steps']+=1
                    except Exception:
                        print(v,v.y(),show_bt(v.bt()));raise
    return st


if __name__=='__main__':print(test())
