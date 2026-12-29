"""第二层活跃标的满价和首串。见 a_exact.md。"""
from __future__ import annotations
from math import comb
from .v_exact import _degree,cost,K

def point(d):
    _degree(d)
    a=d+3
    h=comb(a+2,3)-a+1
    return 1,a,h,h+1,2,a+2,a+2+h,a+2+2*h

def full(d,x,p):
    return ((p,K(x,x)*(d+1)),)

def chain(d,x,z):
    return cost(d,x,x-1)+full(d,x,z)

def tower(d,n):
    _degree(d)
    if type(n)is not int or n<0:raise ValueError("长度必须为自然数")
    return ((),full(d,1,0))+tuple(chain(d,x,0) for x in range(2,n+2))

def bound(d):
    return tower(d,0)+(cost(d,2,1)+((1,()),),)

def length(f,x,i,z,d):
    j=i+1
    while j<len(f) and f[j]==chain(d,x+j-i,z):
        j+=1
    return j-i-1

