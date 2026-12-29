"""孤立满标的逐步 BT 覆盖。见 dormant.md。"""
from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable, _prefix, _word

from . import cnf_upper as cnf
from .strong_anchors import K,I


def _L(x,d):return K(x,x)*d


def _J(x,d):return _L(x,d)+I(x)


def pair(d,s):
    if type(d)is not int or d<0 or type(s)is not int or s<=0:
        raise ValueError("需要非负档号和正重复数")
    return (1,)+(d+3,)*s, ((),)+tuple(((0,_J(i,d)),)for i in range(1,s+1))


def tip(d):
    y,b=pair(d,1)
    return y+(d+4,),b+(((1,()),),)


def _column(c,x,d):
    result=()
    ledger=[]
    for p,h in c:
        k=0
        while k<len(h) and h[k]==K(x,x)[0]:k+=1
        if k==len(h):v=(2*k,0)
        elif h[k:]==I(x):v=(2*k+1,-1)
        else:
            if len(h)!=k+1 or len(h[k])!=2 or h[k]!=((x,()),(h[k][1][0],())):
                raise ArithmeticError("出现支持价以外的高度")
            v=(2*k+1,h[k][1][0])
        while result and result[-1]<v:result=result[:-1]
        result+=(v,)
        ledger.append((result,p))
    return tuple(ledger)


def _letter(x,key):
    k,p=key
    h=_L(x,k//2)
    if k%2:return h+(K(x,p)if p>=0 else I(x))
    return h


@dataclass(frozen=True)
class Chart:
    table:tuple
    depth:tuple
    marks:tuple
    d:int

    @classmethod
    def read(cls,y,d):
        t=wy.encode(y)
        tops=set()
        ps=[]
        for j,c in enumerate(t):
            n=0
            for i,h in enumerate(c):
                if not h:continue
                if i in tops:raise ValueError("最高标叶已被使用")
                p,k=h[0][1:]
                if k==d+1:
                    if p!=i or len(h)!=2 or any(c[i+1:]) or t[i]!=c[:i]:
                        raise ValueError("最高标非直接付款")
                    if any(s not in tops or t[s][i]!=h for s in range(i+1,j)):
                        raise ValueError("同胞不连续")
                    tops.add(j)
                elif k>d:raise ValueError("次数过大")
                if i==p and k==d:n+=1
            ps.append(n)
        return cls(t,tuple(ps),frozenset(tops),d)

    def price(self,h):
        if not h:return ()
        p,k=h[0][1:]
        if k>self.d:return ((2*self.d+1,-1),)
        return ((2*self.d,0),)*self.depth[p]+cnf.price(h,((),)*(p+1),(self.d,))

    def covers(self,b):
        if len(b)!=len(self.table):return False
        paths=tuple(_column(c,x,self.d)for x,c in enumerate(b))
        for x,c in enumerate(self.table):
            if x in self.marks:
                p=wy.bad_root(c)
                if b[x]!=((p,_J(x,self.d)),):return False
            if self.d and b[x] and not b[x][0][1]:return False
            for i,h in enumerate(c):
                if not h:continue
                P=self.price(h)
                s=x
                while s>i:
                    s=next((p for a,p in paths[s]if a>=P),-1)
                if s!=i:return False
        return True


def _ordinary(b,at,pay,d,check):
    x=len(b)-1
    c=b[x]
    keys=_column(c,x,d)
    j,p=next((j,q)for j,(t,q)in enumerate(keys)if t>pay)
    prior=keys[j-1][0]if j else ()
    u=0
    while u<min(len(pay),len(prior)) and pay[u]==prior[u]:u+=1
    tail=tuple((p,_letter(x,h))for h in pay[u:])
    a=c[:j]+tail+((p,()),)
    new=b[:-1]+(a,)
    if check and not reachable(b,new):raise ArithmeticError("前段换字不可达")
    length=len(tuple(_word(new)))
    while p>at:
        new=_prefix(bt_step(new,1),length)
        q,h=new[-1][-1]
        if h or q>=p or new[:-1]!=b[:-1] or new[-1][:-1]!=a[:-1]:
            raise ArithmeticError("降低付款父失败")
        p=q
    if p!=at:raise ArithmeticError("跳过原生控制点")
    return new


def descend(y,b,d,n,*,check=True):
    """输出给定 Y 真支和一个 BT 真后裔，必要时用实际下降作独立认证。"""
    if not y or type(n)is not int or n<0:raise ValueError("需要非空词及自然份数")
    f=Chart.read(y,d)
    if check and (not bt_standard(b)or not f.covers(b)):raise ValueError("不覆盖")
    z=wy.step(y,n)
    x=len(y)-1
    if y[-1]==1 or n==0:
        t=b[:-1]
    else:
        _,seam,a=wy.cut(y)
        if x in f.marks:
            length=f.depth[a]+n
            src=bt_step(b,length)
            cap=src[:-1]+(src[-1][:-1]+((a,()),),)
            if check and not reachable(src,cap):raise ArithmeticError("特殊步的末笔截断失败")
        else:
            u=max(f.price(h)for h in seam[a:])
            cap=_ordinary(b,a,u,d,check)
        t=bt_step(cap,n)
    if check and (t>=b or not bt_standard(t) or not Chart.read(z,d).covers(t)):
        raise ArithmeticError(("覆盖未保持",y,d,n,b,t,z))
    return z,t


def run(d,s,steps,*,check=True):
    y,b=pair(d,s)
    for n in steps:y,b=descend(y,b,d,n,check=check)
    return y,b

