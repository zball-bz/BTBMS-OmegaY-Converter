"""独立检查次行链的候选帽规则。"""
from __future__ import annotations
from .active_frame import *
from collections import Counter


def route(S,j):
    out=[j]
    while j:
        j=S[j-1].core[0]
        out.append(j)
    return tuple(out)


def moved(g,l,n,bt):
    j=g.tip.k//2
    if j<l or not n:return g
    def shift(a):return tuple(moved(t,l,n,bt)for t in a)
    def move(w):return Packet(shift(w.kids),w.v)
    if g.tip.k%2:
        r,hi=g.tip.core
        core=(r+n if r>=l else r,shift(hi))
    else:
        op1=ops(bt)
        core=op1.relabel(g.tip.core,{w:move(w)for w in set(op1.names(g.tip.core))})
    return Tree(Tip(g.tip.k+2*n,core),move(g.low))


def audit(bt,h,c):
    m=max((s.index(bt,e)+1 for e in s.leaves(bt,h)),default=0)
    def seq(S,w,cap):
        for u,v in zip(w,w[1:]):
            if trees(bt,u,v)<0:raise ValueError(('increasing',u,v))
        for z in w:
            if cap is not None and tips(bt,z.tip,cap)>0:raise ValueError(('cap',z,cap))
            one(S,z)
    def one(S,z):
        j=z.tip.k//2
        if j>len(S):raise ValueError(('outside',z,S))
        if z.tip.k%2:
            t=z.tip
            r,hi=t.core
            c['S']+=1
            if r not in route(S,j):raise ValueError(('third impossible',z,S))
            if j<len(S) and tips(bt,t,S[j])>0:raise ValueError(('previous tip',z,S[j]))
            routeT=set(route(S,r))
            for l in range(1,j+1):
                if routeT.intersection(range(l))!=set(route(S,l)[1:]):continue
                p=S[l-1]
                rhs=tuple(moved(g,l,j+1-l,bt)for g in p.core[1])
                if _lex_compare(bt,hi,rhs)>=0:raise ValueError(('overflow',z,p,l,rhs))
                c['r3' if l in routeT else 'r2']+=1
            ns=S[:j]+(t,)
            seq(ns,hi,None)
            seq(ns,z.low.kids,t)
        else:
            c['D']+=1
            f,a=pack(bt,z.tip,m)
            dc.least(bt,f)
            if f>=h:raise ValueError(('whole',f,h))
            for w in ops(bt).names(z.tip.core):
                seq(S[:j],w.kids,None)
                c['cut']+=len(w.kids)
            seq(S[:j],z.low.kids,z.tip)
    seq((),unpack(bt,h),None)


def _lex_compare(bt,a,b):
    from .active_frame import _lex
    return _lex(a,b,lambda x,y:trees(bt,x,y))


def check(N=1500,seed=4910):
    from .frame_checks import samples
    out=Counter()
    for y in samples(N,seed):
        h=dc.tree(False,y).head
        if h>=Y1 or not s.stable(False,h):continue
        h=s.rename(False,h,{v:s.epsilon(False,i)for i,v in enumerate(s.leaves(False,h))})
        b=translate(h)
        try:
            audit(False,h,out)
            audit(True,b,out)
        except ValueError:
            print(h,b)
            raise
        out['pairs']+=1
    return out


if __name__=='__main__':print(check())
