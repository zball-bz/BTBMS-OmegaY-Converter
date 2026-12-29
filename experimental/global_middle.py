"""全额层与同根地址同时出现时的中间收尾。"""
from __future__ import annotations
from dataclasses import dataclass
try:from .global_fork import *
except ImportError:from global_fork import *
parent_read=identify


@dataclass(frozen=True)
class Shift:
    source:Rooted
    stop:int

    def __post_init__(self):
        u=self.source
        if u.local.case!='plus' or type(self.stop)is not int or not 0<=self.stop<u.r:
            raise ValueError('要求由真实局部主位控制，末笔改给在它以前的最初位置')
    def __getattr__(self,k):return getattr(self.source,k)
    @property
    def span(self):return self.r-self.stop
    @property
    def groups(self):return 0 if self.v.top and self.v.m==1 else self.v.m
    @property
    def step_width(self):return self.span+self.groups+1
    @property
    def true_width(self):return self.span+self.v.width+1
    @property
    def b(self):return self.local.i-1
    def table(self):
        a=self.source.table()
        last=a[-1]
        k=self.p+self.stop
        middle=(self.H,)*(self.stop+1)+tuple(plus(self.H,t,self.d)for t in range(k+1,self.q))
        s=last[:self.p]+middle+(plus(self.H,self.q,self.b),)+last[self.q+1:]
        return a[:-1]+(s,)
    def form(self):
        f=self.source.form()
        return f[:-1]+(f[-1][:-1]+((self.stop,bare),),)
    def y(self):
        x=self.source.y()
        return x[:-1]+(x[-1]-self.span,)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()
    def branch(self,n):return gr.step(self.form(),n)


def identify(bt,t):
    t=tuple(t)
    if len(t)<3:raise ValueError('输入太短')
    if bt:
        b=gr.encode(t,check=False)
        if not b[1] or not b[-1]or b[-1][-1][1]!=bare:raise ValueError('没有相应的末裸')
        r=0
        while r+1<len(b) and b[r+1]==tuple((r,h)for g,h in b[1]):r+=1
        s=b[-1][-1][0]
        if not s<r:raise ValueError('末裸不在全额段内部')
        base=b[:-1]+(b[-1][:-1]+((r,bare),),)
        source=parent_read(True,gr.decode(base))
    else:
        a=w.encode(t,check=False)
        p=next((i-1 for i in range(1,len(a)-2)if a[i+1][i] and a[i+1][i][0][1]<i),-1)
        if p<0:raise ValueError('没有共同的最高行')
        H=a[p+1][p]
        r=0
        while p+r+1<len(a[-2])and a[-2][p+r+1]==H:r+=1
        if not r or a[-1][p]!=H:raise ValueError('没有保留最初的最高格')
        s=0
        while s<r and a[-1][p+s+1]==H:s+=1
        if s==r:raise ValueError('没有中间收尾')
        source=parent_read(False,t[:-1]+(t[-1]+r-s,))
    v=Shift(source,s)
    if v.at(bt)!=t:raise ValueError('中间位重建失败')
    return v


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def endpoints(D=2,L=2,M=3,N=900,seed=9211):
 rng=Random(seed)
 inp=[v for v in entries(D,L,M)if v.local.case=='plus']
 rng.shuffle(inp)
 store={}
 out=Counter()
 for obj in inp[:N]:
    for s in range(obj.r):
       a=Shift(obj,s)
       try:
           y,b=a.y(),a.bt()
           assert w.standard(y) and bt_standard(b)
           assert w.decode(a.table())==y
           assert identify(False,y)==identify(True,b)==a
           assert y not in store
           assert b<obj.bt()
           store[y]=b;out['early']+=1
       except:print('error',obj,s);raise
    store[obj.y()]=obj.bt()
    out['base']+=1
    if obj.local.i<obj.d+1:out['cut']+=1
 keys=sorted(store)
 v=[store[y]for y in keys]
 assert v==sorted(set(v))
 return out


if __name__=='__main__':print(endpoints())
