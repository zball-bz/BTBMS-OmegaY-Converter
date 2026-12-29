"""从 BT 的附高正文和每列末槽核对一支的相邻记录界。"""
from __future__ import annotations
from collections import Counter
import sys
from low.native_bt import bt_step, _word
from full import grades as gr, grade_order_y as gy
from experimental import graded_letters as g, grade_gap as gap, grade_gap_colours as co
if __package__:
    from .physical_branch_sets import source
else:
    from physical_branch_sets import source


def terminal(code):
    out=set()
    for col in code:
        for i,(_, (d,t)) in enumerate(col):
            if t:
                out.add(d+1)
                out.update(terminal(t))
            elif d and i+1==len(col):
                out.add(d)
    return out


def records(y):
    return set(gy.slots(gy.encode(y,check=False)))|{0,1}


def neighbours(R):
    return R|{x+1 for x in R}|{x-1 for x in R if x}


def audit_one(b,y,s,nmax,limit,cross):
    z=gr.encode(b,check=False)
    col=co.colours(b,check=False)
    H=terminal(z)
    assert H<=col.A, ('terminal',gap.format_bt(z),H,col)
    assert records(y)==col.records
    s['terms']+=1
    s['missing']+=int(bool(col.bt-col.A))
    for n in range(nmax+1):
        v=gr.step(z,n)
        actual=bt_step(b,n)
        assert v==gr.encode(actual,check=False)
        pay=set(gap.active(v))-{0}
        assert pay<=col.bt|{t-1 for t in H if t>1}
        assert pay<=col.records|{t-1 for t in col.records if t}
        s['steps']+=1
        if len(tuple(_word(actual)))>limit:
            s['long']+=1
            continue
        act=co.colours(actual,check=False)
        assert terminal(v)<=act.A
        assert act.records<=neighbours(col.records),('records',z,v,col,act)
        s['read']+=1
        if cross:
            u=g.invert(actual,check=False)
            assert records(u)==act.records
            s['integer']+=1


def matrix(e,D):
    assert 1<=e<=D-4
    C=gr.BARE
    A=(D-1,())
    J=(e,())
    def K(x):
        return (D-1,(((x,C),(0,C)),))
    return ((),((0,K(1)),(0,A)),
            ((1,K(2)),(1,A),(1,C),(1,C)),
            ((2,K(3)),(2,J),(1,C)),
            ((1,K(4)),(1,A),(1,C)),
            ((4,K(5)),(4,A),(4,C),(4,C)),
            ((5,K(6)),(5,J),(1,A),(1,C)))


def family(e=2,D=6,nmax=1):
    z=matrix(e,D)
    b=gr.decode(z,check=True)
    A=frozenset((e,D-1,D))
    assert co.colours(b)==co.Colours(A,frozenset())
    y=g.invert(b,check=True)
    if (e,D)==(2,6):
        assert y==(1,8,9,2,10,17,96,1542,18073)
    out=Counter()
    audit_one(b,y,out,nmax,10000,1)
    H=co.Colours(A,frozenset({e}))
    for n in range(nmax+1):
        v=bt_step(b,n)
        assert co.colours(v)==H
        assert records(g.invert(v,check=True))==H.records
    print('matrix',e,D,'N',nmax,'Y',y,'R',sorted(records(y)),'R1',sorted(H.records))


def run(d,n,seed,mode,lim,m=1,L=85,both=0):
    st=Counter()
    for y,b in source(d,n,seed,mode,lim):
        if b is None:b=g.predict(y,check=False)
        audit_one(b,y,st,m,L,bool(both))
    print(dict(st))


if __name__=='__main__':
    action,*args=sys.argv[1:]
    {'run':run,'family':family}[action](*map(int,args))
