"""A family with degree D and n ordered plateau demands. Only fixed terminal K slots.
Checks genuine N+1 non-maximal old-history returns, including different physical parent counts.
Use python3 -B -m experimental.old_stairs.
"""
from full import weak_y as w, template_self as ts
from experimental import graded_letters as g
from experimental.graded_origin import Trace, paid
from low.native_bt import show_bt
from collections import Counter
from math import comb

def raw(D,t):
    assert D>=1 and tuple(t)==tuple(sorted(t,reverse=True)) and D>t[0]>=t[-1]>=0
    P=w.extend((),2,D)
    col=(g.L,g.B,P)
    A=[(),(g.L,),(g.L,g.B),col]
    for j in t:
        col+=(w.extend((),2,j),)
        A.append(col)
    return tuple(A)

def active(A):
    """Relative permission. At least one returned period still matches to the end."""
    y=w.decode(A,check=False)
    assert w.encode(y,check=False)==A
    P=w.packed(y+(1,), False)[1]
    c=Counter()
    for z in range(3,len(A)):
      for q in range(2,z):
        assert A[z][:q]==A[q]
        c['returns']+=1
        d=z-q
        for X in range(z+1,len(A)):
            b=w._copy(P,A,A[X-d],q,d)
            if b!=A[X]:
                assert A[X][::-1]<b[::-1]
                c['strict']+=1
                break
            c['period']+=1
        else:
            c['exact']+=1
    return c

def expected(D,t):
    out=[()]
    for i in range(1,len(t)+2):
        P=(t[:i-1])
        L=lambda k: (((i,()),(i,())),)*k
        K=L(D-1)+(((i,()),(0,())),)
        row=((i-1,K),)
        for j in reversed(range(1,i)):
            v=P[j-1]
            if v and (j==i-1 or P[j]<v):
                row+=((j,L(v)),)
        if D>1 and (not P or P[0]<D-1):
            row+=((0,L(D-1)),)
        row+=((0,()),)
        out.append(row)
    return tuple(out)

def check(D,t,show=False):
    A=raw(D,t)
    T=expected(D,t)
    y=w.decode(A,check=False)
    c=active(A)
    assert ts.stable(False,y[2:])
    F=g.get(False)
    H=g.yread(y[2:])
    Z=g._decode(g.bwrite(tuple(F.tree(z,0) for z in H)))
    assert Z==T,(D,t,'expected',show_bt(T),'actual',show_bt(Z))
    assert g.deflate(T)==T
    assert g.inflate(T)==T
    assert g.bt_standard(T)
    assert g.get(False).head(y[2:])==g._encode(T)
    assert g.get(True).head(g._encode(T))==y[2:]
    if show: print(D,t,y,show_bt(T))
    return c

if __name__=='__main__':
    c=Counter()
    for D,t in [(8,(3,)*4),(8,(0,)*5),(1,(0,)*6),(3,(2,)*4),(6,(4,3,3,2,1,0,0)),(8,(7,6,4,4,3,0)),(12,(3,2,2,1,1,1,0,0,0,0)),(22,(4,3,2,1,0)),(50,(1,1,1,1,0))]:
        c+=check(D,t,D<=6)
    print(c)
