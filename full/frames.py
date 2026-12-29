"""分层的同父开放高度。用离散真支先定位，再读取装入的材料。"""
from __future__ import annotations

from functools import lru_cache
from experimental import m_payload, shared_tail
from full import pure_cuts


def endpoints(bt,v,r,n):
    frame=m_payload.Frame(v,r,n)
    return frame.build(bt,((),)),frame.high(bt)


@lru_cache(maxsize=4096)
def locate(bt,t,v,r):
    """返回不超过 t 的最后一个材料框架及其位置，-1 在内，0 命中上端，1 越过上端。"""
    a,_,_=pure_cuts.locate(bt,t,v,r)
    if isinstance(a,pure_cuts.Pure):return None,None
    n=0 if a is None else a.step
    h=m_payload.Frame(v,r,n)
    upper=h.high(bt)
    if t>upper:
        q=m_payload.Frame(v,r,n+1)
        if t>=q.build(bt,((),)):
            return q,-1
    return h,(t>upper)-(t<upper)


def status(bt,t,v,r):
    h,side=locate(bt,t,v,r)
    if h is None:return None
    if side==0:return h.high(not bt),("whole_limit",v,r,h.number)
    if side==-1 and t==h.build(bt,((),)):
        return h.build(not bt,((),)),("whole_origin",v,r,h.number)
    return None


@lru_cache(maxsize=4096)
def materials(bt,t,v,r):
    """只读完整匹配的末段。外层输入的标准性已在调用方检查。"""
    h,side=locate(bt,t,v,r)
    if side!=-1:return None
    try:
        m=h.read(bt,t)
        if m is not None and all(s<t for s in m):
            return h,m,None
    except (ValueError,IndexError):
        pass
    if h.number or r!=1 or len(v)!=1:return None
    data=shared_tail.read(bt,h.d,t)
    if data is not None and all(s<t for s in data[0]):return h,*data
    return None


def build(bt,h,m,tail):
    if tail is None:return h.build(bt,m)
    return shared_tail.build(bt,h.d,m,tail)


def compare(y,b,v,r,rec):
    a,e=locate(False,y,v,r)
    c,f=locate(True,b,v,r)
    if a is None or c is None:return None
    if (a,e)!=(c,f):return 1 if (a,e)>(c,f)else -1
    if e==0:return 0
    if e>0:return None
    Y=materials(False,y,v,r)
    B=materials(True,b,v,r)
    if Y is None or B is None:return None
    _,m,t=Y
    _,n,u=B
    for s,h in zip(m,n):
        z=rec(s,h)
        if z!=0:return z
    if len(m)!=len(n):return 1 if len(m)>len(n) else -1
    j=() if t is None else t+(0,)
    k=() if u is None else u+(0,)
    return (j>k)-(j<k)
