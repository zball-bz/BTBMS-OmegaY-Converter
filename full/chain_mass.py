"""共同首根上的行权逆变换。非负下三角矩阵，按相对号计算。"""
from __future__ import annotations
from functools import lru_cache
from math import comb
from itertools import accumulate


def unit(n):
    return tuple((0,)*i+(1,) for i in range(n))


def next_matrix(before):
    """P_d -> P_(d+1)。P_(-1) 为单位阵。"""
    out=[]
    for j,a in enumerate(before):
        if not j:
            out.append((1,))
            continue
        b=[0]*(j+1)
        for k in range(1,j+1):
            c=a[k]
            if not c:continue
            for h,g in enumerate(out[k-1],1):
                b[h]+=c*g
        b[0]=a[0]+b[1]
        out.append(tuple(b))
    return tuple(out)


@lru_cache(maxsize=64)
def weight(n,d):
    """取 n 个位置上的 P_d，包含卡住这段的首位。"""
    if type(n)is not int or type(d)is not int or n<0 or d< -1:raise ValueError
    k=n*(n-1)//2
    prev=unit(n)
    if d<k or k==0:
        if not k or d<0:return prev
        if d==0:return tuple((1,)*(i+1)for i in range(n))
        for _ in range(d+1):prev=next_matrix(prev)
        return prev
    # 从 -1 至 k-1 真值插值，在 d 处取值。
    q=d+1
    v=comb(q-1,k)*(-1 if k%2 else 1)
    out=[[0]*j+[v]for j in range(n)]
    for h in range(1,k+1):
        v=-v*(q-h+1)*(k-h+1)//(h*(q-h))
        prev=next_matrix(prev)
        for row,r in zip(out,prev):
            for i,a in enumerate(r):row[i]+=v*a
    return tuple(map(tuple,out))


def act(M,x):
    if len(M)!=len(x):raise ValueError
    return tuple(sum(u*v for u,v in zip(row,x))for row in M)


def direct(levels,extra=0):
    """依次写入次数，末次用同一首号再延长 extra 个位置。"""
    if type(extra)is not int or extra<0 or any(type(n)is not int or n<0 for n in levels):raise ValueError
    if not levels:return (1,)*(extra+1)
    v=(1,)*(extra+1)
    for d in reversed(levels):
        v=act(weight(len(v)+1,d),(1,)+v) if d else tuple(accumulate((1,)+v))
    return v

def inverse(P):
    """单位下三角阵求逆。每行只存对角线以前及对角项。"""
    out=[]
    for j,row in enumerate(P):
        t=[0]*j+[1]
        for k,a in enumerate(row[:j]):
            if a:
                for h,v in enumerate(out[k]):
                    t[h]-=a*v
        out.append(tuple(t))
    return tuple(out)


def forward(k,d):
    """k 个实际点，外加末位累计质量。处理首根的次数 0 至 d−1。"""
    if type(k)is not int or k<=0 or type(d)is not int or d<0:raise ValueError
    J=inverse(weight(k+1,d-1))
    top=tuple(row+(0,)*(k-i)for i,row in enumerate(J[:-1]))
    bottom=tuple(J[k-1][i]-J[k][i]-int(i==k-1)for i in range(k))+(1,)
    return top+(bottom,)

