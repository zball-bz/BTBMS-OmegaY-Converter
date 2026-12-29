"""Counterexample to the unconditional A_0 <= A in §10.3 before skipping leaf targets.
Run with python3 -B -m experimental.counter103."""
from experimental import graded_letters as g
from experimental.graded_origin import Trace, paid
from experimental import graded_old_limit as old
from experimental.graded_first_local import interval
from full import weak_y as w, template_self as ts

def check(y,q,z):
    A=w.encode(y,check=True)
    assert ts.stable(False, y[2:])
    assert A[z][:q]==A[q] and A[z][q]==g.P
    t=Trace(y[2:])
    three=(g.EMPTY,)*3
    assert tuple(paid(t.T[q]))[-1][-1]==tuple(paid(t.T[z]))[-1][-1]==three
    assert len(t.T[q])==len(t.T[z])==3
    assert old.stop(t,q)==old.stop(t,z)==None and old.last_period(t,q,z)==z
    p=w.packed(y+(1,),False)[1]
    child=y[z]+p[z].mass(g.L)+1
    short=Trace(y[2:]+(child,))
    assert w.encode(y+(child,),check=True)[-1][z]==g.B
    M=interval(t,q)
    M0=interval(short,q)
    assert g.packets(False,M,M0)<0
    print('y,q,z,child',y,q,z,child,'A_0>A')

if __name__=='__main__':
    for n in range(2,14):
        from math import comb
        y=(1,2)+tuple(i+3+comb(i+3,3) for i in range(n+1))
        check(y,len(y)-2,len(y)-1)
