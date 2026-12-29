"""在已有多层转交的预报中间或末尾故意上调，保留续文，核对本侧首差。"""
from collections import Counter
from full import weak_y as w
from experimental import graded_first_chain as chain
from experimental import graded_first_local as loc, graded_gate as gg, graded_letters as g


def charges(y, q):
    a=g.prepare(y)
    for i in range(q, len(a)):
        if i in a.mark:
            u=g.amount(y, a, i, tuple(range(2, i)))
            actual=gg.settle(u)
            if i not in a.owner or i in a.plus and a.effective[i]==a.ownD[i]:
                if u and u[0][0]==a.mark[i]:
                    assert actual and actual[0]==u[0], ("first payment", y, q, i)


def run_case(y, z, q, st):
    Y=y[:-1]+(y[-1]-1,)
    for X in range(z+1, len(Y)):
        _,active=loc.active(Y,X)
        for k in (1,3):
            m=Y[X]+k
            hits=[t for t in active if t[2]<m]
            if not hits or min(hits)[3:]!=(q,z):
                continue
            control=Y[:X]+(m,)
            for tail in [(),(m+1,m+2),(m+3,m+5,m+4),(m+4,m+5,m+6),(Y[z]+1,)]:
                u=control+tail
                h=u[2:]
                try:
                    w._unpack(u+(1,),False,adaptive=True)
                    gs=g.yread(h)
                    loc.Scope().apply(gs)
                    if g.ywrite(gs)!=h:
                        st["not_recovered"]+=1
                        continue
                except (w._Compress,ValueError,IndexError,KeyError,StopIteration,
                        ArithmeticError,RuntimeError,AssertionError):
                    st["outside"]+=1
                    continue
                t=loc.Trace(h)
                if q not in t.T or z not in t.T:
                    st["omitted"]+=1
                    continue
                if q+1 in t.A.owner and q+1 not in t.A.plus and t.A.raw[q+1]:
                    st["private_nonempty"]+=1
                c=Counter()
                loc.audit(h,q,z,X,c)
                charges(u,q)
                charges(u[:z]+(u[z]+1,),q)
                charges(loc.moved_successor(u,q,z),z)
                st.update(c)
                st["interior"]+=int(X<z+(z-q))


def transfer_case():
    h=(4,12,45,77)
    a=g.prepare((1,2)+h)
    raw=g.amount((1,2)+h,a,4,(2,3))
    assert raw==((2,g.up(2)),(2,g.up(3)),(2,g.EMPTY))
    assert gg.settle(raw)==raw[1:]
    assert g.ywrite(g.yread(h))==h


def run(d=4,k=2,n=1):
    transfer_case()
    st=Counter()
    for args in chain.cases(d,k,n):
        if args[-2]<1:
            continue
        y,q,z=chain.candidate(*args)
        run_case(y,z,q,st)
        st["inputs"]+=1
    return dict(st)


if __name__=="__main__":
    import sys
    print(run(*map(int,sys.argv[1:])))
