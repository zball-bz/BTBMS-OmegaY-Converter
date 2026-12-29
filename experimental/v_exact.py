"""活跃标叶极限和每个满额载体。见 v_exact.md。"""
from __future__ import annotations
from .strong_anchors import K


def _degree(d):
    if type(d)is not int or d<=0:raise ValueError("仅适用 d≥1")


def point(d):
    _degree(d)
    a=d+3
    return 1,a,a+1,2,a+2,2*a+2


def cost(d,x,p):
    L=K(x,x)*d
    return (p,L+K(x,p)),(p,L)


def tower(d,n):
    _degree(d)
    if type(n)is not int or n<0:raise ValueError("份数不得为负")
    return ((),)+tuple(cost(d,x,x-1)for x in range(1,n+1))


def bound(d):
    _degree(d)
    return ((),cost(d,1,0)+((0,()),))


def length(f,x,i,d):
    """在原层中完整追踪紧邻的满额孩子，遇到第一处不相等就停止。"""
    j=i+1
    while j<len(f)and f[j]==cost(d,x+j-i,x+j-i-1):
        j+=1
    return j-i-1


def high(h,x,d,p):
    """和 K_{d,p} 比较。"""
    t=K(x,x)*d+K(x,p)
    return int(h>t)-int(h<t)

