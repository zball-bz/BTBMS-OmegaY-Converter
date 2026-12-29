"""任意正档中，以所有纯裸根列为高名的整段价格。"""
from __future__ import annotations
from functools import lru_cache

if __package__:
    from . import template_active as op, template_self as sx
else:
    import template_active as op,template_self as sx
from full import template_y_weak_epsilon as ep
from full import graft_y as gy
Key=op.Key
high,old=op.high,op.old
OMEGA=high(Key(1))
A=high(Key(0,2))


def _head(d):
    if type(d)is not int or d<1:raise ValueError("档号须为正数")
    x,f,m,_=Key(d,1).head(False)
    return x,f,m


@lru_cache(maxsize=16384)
def frame(d,j):
    """返回 M_j 以前的词以及 M_j。"""
    if type(j)is not int or j<2:raise ValueError("位置下标不能小于 2")
    x,f,m=_head(d)
    a=[4,x,f]
    for l in range(3,j+1):
        x+=1<<l
        f+=x
        a.extend((m,m+(1<<(l-1)),1<<l,x,f))
        m=2*f-x
    return tuple(a),m


def unit(d,j):
    if j==2:return op.install(False,d,A)
    p,m=frame(d,j-1)
    return p+(m,m+(1<<(j-1)))


def limit(d):return unit(d,3)+(9,)


def gap(j,k,final=False):
    if final and k==2:return 3
    return (1<<j)-(1<<(j-k+1+int(final)))+1+int(final)


def _stage(gamma):
    if not gamma or not ep.valid_cnf(gamma):raise ValueError("价格不为正的康托尔式")
    j=0
    for tag,a in ep.leaves(gamma):
        if not tag:
            if type(a)is not int or a<0:raise ValueError("普通叶下标错误")
            continue
        if a.level or a.index<2:raise ValueError("高名不在裸列初段")
        j=max(j,a.index)
    return j


def _put(gamma,m,j,last):
    v=op.seq(gamma)
    out=[]
    i=0
    while i<len(v):
        z=v[i]
        q=max(ep.leaves(z),default=(0,0))
        if not q[0]:break
        w=op.seq(z)
        if w[0]==ep.Atom(q):w=w[1:]
        right=last and i==len(v)-1
        x=m+gap(j,q[1].index,right and not w)
        out.append(x)
        out.extend(_put(op.num(w),x,j,right))
        i+=1
    out.extend(op._weak_y(m,op._restore(False,op.num(v[i:]))))
    return tuple(out)


def install(bt,d,gamma):
    if gamma==OMEGA:return op.install(True,d,gamma) if bt else limit(d)
    j=_stage(gamma)
    if bt or not j:return op.install(bt,d,gamma)
    if gamma==high(Key(0,j)):return unit(d,j)
    p,m=frame(d,j)
    out=list(p)
    for i,v in enumerate(op.seq(gamma),1):
        out.append(m)
        out.extend(_put(v,m,j,i==len(op.seq(gamma))))
    return tuple(out)


@lru_cache(maxsize=16384)
def _ranks(j,last):
    return {gap(j,k,last):k for k in range(2,j+1)}


def _get(word,m,j,last):
    out=[]
    start=0
    while start<len(word) and word[start]>m+1:
        x=word[start]
        end=start+1
        while end<len(word) and word[end]>x:end+=1
        right=last and end==len(word)
        k=_ranks(j,right and end==start+1).get(x-m)
        if k is None:raise ValueError("没有对应的早名")
        z=_get(word[start+1:end],x,j,right)
        out.append(op.leading(Key(0,k),z))
        start=end
    tail=(1,)+tuple(q+1-m for q in word[start:])
    if not gy.thin_standard(tail):raise ValueError("末尾不是薄词")
    v=op._old(False,gy.oy.log_omega(tail))
    return op.num(tuple(out)+op.seq(v))


def project(bt,h):
    if bt:
        d,t=op.project(True,h)
        if t!=OMEGA:_stage(t)
        return d,t
    if len(h)<2 or h[0]!=4:raise ValueError("需给出实头")
    d=h[1]-8
    if h==limit(d):return d,OMEGA
    if h>limit(d):raise ValueError("超过这一段的上界")
    if h<=unit(d,2):
        d,t=op.project(False,h)
        if t==A or not _stage(t):return d,t
        raise ValueError("在第一枚高名以前已经用到更高名")
    j=2
    while True:
        u=unit(d,j+1)
        if h==u:return d,high(Key(0,j+1))
        if h<u:break
        if len(u)>len(h):raise ValueError("没有符合的入口")
        j+=1
    p,m=frame(d,j)
    if h[:len(p)+1]!=p+(m,):raise ValueError("首段没有完全对齐")
    cuts=[i for i in range(len(p),len(h))if h[i]==m]+[len(h)]
    t=op.num(tuple(_get(h[i+1:z],m,j,z==len(h)) for i,z in zip(cuts,cuts[1:])))
    if install(False,d,t)!=h:raise ValueError("末笔或低孩子不合格")
    return d,t


def atom(bt,h):
    """配自返原子。与模板自返递归合用。"""
    try:return install(not bt,*project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        pass
    try:
        k=op.is_anchor(bt,h)
        return op.anchor(not bt,k)
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def display(d,t):
    from low.native_bt import show_bt
    print(install(False,d,t))
    print(show_bt(((),)+install(True,d,t)))
