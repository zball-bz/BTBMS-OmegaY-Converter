"""两笔 K 到纯双列内层的各个已标定构造，比较先检查大区间。"""
from __future__ import annotations

from functools import lru_cache
from experimental import deep_heads as deep, aheads as ah, aplus, multik as mk, stack_fee as sf
from full.closed_fees import Shared


def _index(bt,d,t):
    if t<Shared.root(bt,d):return 0,0
    j,e=sf.locate(bt,t,d)
    if j>=0:return 3,j
    if t>=ah.summit(bt,d):return 2,3 if t>=deep.root(bt,d) else 2
    if t>=aplus.top(bt,d):return 2,1
    if t>=mk.top(bt,d):return 2,0
    return 1,mk.branch_index(bt,d,t)


@lru_cache(maxsize=2048)
def index(bt,d,t):
    return _index(bt,d,t)


def landmarks(bt,d,t):
    """每个元素含本侧值和一份惰性构造，只在需要时制造另一侧高度。"""
    j,n=index(bt,d,t)
    if j==0:return
    if j==3:
        for k in range(n,min(d+1,n+2)):
            yield sf.StackFee(d,k).at(bt),("stage",d,k)
    elif j==2:
        yield mk.top(bt,d),("many_sup",d)
        yield aplus.top(bt,d),("upper_pair",d)
        yield ah.summit(bt,d),("row_sup",d)
        if n==1:
            c=ah.floor(bt,d,t)
            if c:
                for k in (c[0],c[0]+1):yield ah.anchor(bt,d,k),("row_head",d,k)
        if n>=2:yield deep.root(bt,d),("inner_parent",d)
        if n>=2:yield sf.StackFee(d,0).at(bt),("stage",d,0)
    else:
        for m in (n,n+1):
            yield mk.anchor(bt,d,m),("many",d,m)


def at(bt,tag):
    name,d,*r=tag
    if name=="inner_parent":return deep.root(bt,d)
    if name=="stage":return sf.StackFee(d,*r).at(bt)
    if name=="row_sup":return ah.summit(bt,d)
    if name=="row_head":return ah.anchor(bt,d,*r)
    if name=="many_sup":return mk.top(bt,d)
    if name=="upper_pair":return aplus.top(bt,d)
    if name=="many":return mk.anchor(bt,d,*r)
    raise ValueError("未知高度类型")


def match(bt,d,t):
    for y,tag in landmarks(bt,d,t):
        if y==t:return at(not bt,tag),tag
    return None


def materials(bt,d,t):
    j,n=index(bt,d,t)
    if j==1:
        for method,key in ((mk.read,"multi_name"),(mk.read_before,"multi_before")):
            data=method(bt,d,t)
            if data is not None:
                count,mats,tail=data
                return key,(),count,mats,tail
    if j==2 and not n:
        data=aplus.read(bt,d,t)
        if data is not None:return "outer_material",*data
    if j==2 and n==2:
        a=deep.read(bt,d,t)
        if a is not None:
            heads,last=a
            return "root_heads",heads,len(heads),(last,),None
    if j==2 and n<2:
        for key,op in (("several_heads",ah.read),("several_heads_before",ah.read_before)):
            data=op(bt,d,t)
            if data is not None:
                heads,ordinary,tail=data
                return key,tuple(p for i,p in heads),tuple(i for i,p in heads),ordinary,tail
    return None


def build(bt,d,key,extra,count,mats,tail):
    if key=="root_heads":return deep.build(bt,d,extra,mats[0],verify=False)
    if key.startswith("several_heads"):
        op=(ah.build if key=="several_heads"else ah.before)
        return op(bt,d,tuple(zip(count,extra)),mats,tail,verify=False)
    if key=="outer_material":return aplus.build(bt,d,extra,count,mats,tail,verify=False)
    op=mk.build if key=="multi_name" else mk.before
    return op(bt,d,count,mats,tail,verify=False)


def compare(d,y,b,recur):
    a=index(False,d,y)
    c=index(True,d,b)
    if a!=c:return 1 if a>c else -1
    if a==(2,2):
        s,e=deep.floor(False,d,y,verify=False)
        t,f=deep.floor(True,d,b,verify=False)
        z=recur(s,t)
        if z!=0:return z
        if e or f:return int(f)-int(e)
    if a==(2,1):
        x=ah.floor(False,d,y)
        u=ah.floor(True,d,b)
        if x and u:
            if x[0]!=u[0]:return 1 if x[0]>u[0] else -1
            z=recur(x[1],u[1])
            if z!=0:return z
            if x[2]or u[2]:return int(u[2])-int(x[2])
    if a==(2,0):
        s,e=aplus.floor(False,d,y)
        t,f=aplus.floor(True,d,b)
        z=recur(s,t)
        if z!=0:return z
        if e or f:return int(f)-int(e)
    return inner_compare(d,y,b,recur)


def _letters(data):
    tag,extra,count,mats,tail=data
    if tag=="root_heads":return tuple((1,p)for p in extra),mats,()
    if tag.startswith("several_heads"):
        heads=tuple(zip(count,extra))
    else:
        heads=tuple((1,s)for s in extra)+((1,()),)*count
    if tail is None:charges=()
    elif tag.endswith("before"):charges=tuple(2*t for t in tail[:-1])+(2*tail[-1]-1,)
    else:charges=tuple(2*t for t in tail)+(0,)
    return heads,mats,charges


def inner_compare(d,y,b,recur):
    p=materials(False,d,y)
    q=materials(True,d,b)
    if p is None or q is None:return None
    h,u,t=_letters(p)
    g,v,s=_letters(q)
    for (a,x),(c,z) in zip(h,g):
        if a!=c:return 1 if a>c else -1
        diff=recur(x,z)
        if diff!=0:return diff
    if len(h)!=len(g):return 1 if len(h)>len(g) else -1
    for x,z in zip(u,v):
        diff=recur(x,z)
        if diff!=0:return diff
    if len(u)!=len(v):return 1 if len(u)>len(v) else -1
    return (t>s)-(t<s)
