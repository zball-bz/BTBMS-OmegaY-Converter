"""弱岩浆 ω-Y 反读记录上的任意次数重标。见 grade_order_y.md。"""
from __future__ import annotations
from functools import lru_cache
from . import polynomial_y as big, weak_y as w


def records(c):
    """从右向左只记严格新高。"""
    a=()
    out=[]
    for p in reversed(range(len(c))):
        if c[p]>a:
            a=c[p]
            out.append((p,a))
    return tuple(out)


@lru_cache(maxsize=8192)
def encode(y,*,check=True):
    return tuple(records(c)for c in w.encode(y,check=check))


def slots(code):
    return tuple(sorted({d for row in code for p,h in row for _,d in w.pairs(h)}))


def move(code,f):
    """f 可以是字典或整数函数，只需在实际记录的次数上严格增加。"""
    U=slots(code)
    v=tuple(f(x) if callable(f) else f[x]for x in U)
    if any(type(k)is not int or k<0 for k in v)or any(i>=j for i,j in zip(v,v[1:])):
        raise ValueError("次数须给出严格递增的自然数")
    phi=dict(zip(U,v))
    def tick(h):
        return tuple((0,q,phi[d])for q,d in w.pairs(h))+(w.END,)
    return tuple(tuple((p,tick(h))for p,h in c) for c in code)


def restore(code,*,check=True):
    """给记录，回填无记录位置。不逐项移动已被遮住的分量。"""
    A=[];P=[];y=[]
    for x,row in enumerate(code):
        z=[()]*x
        i=x;v=()
        for p,h in row:
            if not (0<=p<i and v<h):
                raise ValueError("记录的父和地址次序有误")
            z[p]=h
            for j in range(p):
                if A[p][j]>z[j]:
                    z[j]=max(z[j],min(A[p][j],P[j].floor(h)))
            i=p;v=h
        c=tuple(z)
        y.append(w._save(P,c,check))
        A.append(c)
        if x+1<len(code):P.append(big.Profile(A,y))
    return tuple(y)



def rename(y,f,*,check=True):
    y=tuple(y)
    new=move(encode(y,check=check),f)
    t=restore(new,check=check)
    if check and encode(t)!=new:raise ArithmeticError("次数重标后的记录回读失败")
    return t


def squeeze(y,*,check=True):
    y=tuple(y)
    S=slots(encode(y,check=check))
    return rename(y,{k:n for n,k in enumerate(S)},check=check),S


def left(y,f,*,check=True):
    """次数重标的左极限。f 在全体自然数上严格递增。"""
    y=tuple(y)
    if not y:return ()
    if check:encode(y)
    if y[-1]==1:return rename(y[:-1],f,check=check)
    lower=rename(y[:-1]+(y[-1]-1,),f,check=False)
    return lower[:-1]+(lower[-1]+1,)


def verify(y,f,m=2):
    target=rename(y,f)
    u=tuple(y)
    base,s=squeeze(u)
    if rename(base,s.__getitem__)!=u:raise ArithmeticError("逆重标失败")
    if not y or u[-1]==1:return target
    cap=left(u,f)
    if not cap<=target:raise ArithmeticError("左极限超出目标")
    for i in range(m+1):
        z=w.step(u,i)
        r=rename(z,f)
        if r!=w.step(cap,i,check=False):raise ArithmeticError(("展开未交换",y,i,r))
    return target
