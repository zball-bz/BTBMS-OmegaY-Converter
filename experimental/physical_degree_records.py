"""只作 Y 内的严格记录重标，核对普通分解、冠、字母和各次升层。"""
from collections import Counter
from functools import lru_cache
from full import grade_order_y as gy, template_self as ts, template_y_weak_epsilon as ep, weak_y as w,double_code as dc
from full.embedding import bt_standard
from low.native_bt import _word,show_bt
from experimental import graded_preledger as pl, graded_letters as g
from experimental.strong_crown import crown,open_crown
if __package__:
    from .physical_degree_support import record_degrees as R
else:
    from physical_degree_support import record_degrees as R

@lru_cache(maxsize=8192)
def rename(t,k):
    if not t:return ()
    F=lambda i:i if i<=1 else i+1 if k<0 else (i+1 if i>=k else i)
    raw=gy.move(gy.encode(t,check=False),F)
    z=gy.restore(raw,check=False)
    assert gy.encode(z,check=False)==raw,('record',t,z,raw)
    return z

def test(y,k,st):
    f=lambda y:rename(y,k)
    h=lambda d:f((1,2)+d)[2:]
    def cn(v):
        z=ep.cnf(v,'y')
        z1=ep.rename_cnf(z,{u:f(u)for u in ep.leaves(z)})
        assert ep.cnf(f(v),'y')==z1,('cnf',v,f(v))
        assert R(v)<=set().union({0,1},*(R(u)for u in ep.leaves(z))),('cnfsupport',v)
        return tuple(ep.leaves(z))
    def checks(t):
        assert f(t)[:2]==(1,2)
        w0=dc.encode(False,t)
        w1=tuple(h(s)for s in w0)
        assert dc.encode(False,f(t))==w1,('dc',t,f(t),w0,w1,dc.encode(False,f(t)))
        assert R(t)<=set().union({0,1},*(R((1,2)+d)for d in w0)),('dcsupport',t)
        return w0
    def qmap(q):
        return dc.Node(h(q.head),tuple(qmap(z)for z in q.children),f(q.exponent))
    def walk(d):
        q=dc.tree(False,d);b=qmap(q)
        assert dc.tree(False,h(d))==b,('tree',d,h(d),dc.tree(False,h(d)),b)
        st['tree']+=1
        for r in ts.walk(q):head(r)
    seen=set()
    def head(z):
        if z in seen:return
        seen.add(z)
        J=h(z)
        assert ts.stable(False,z)==ts.stable(False,J)
        if ts.stable(False,z):return
        st['lift']+=1
        a=ts.lift(False,z)
        b=ts.Lift(tuple(map(h,a.word)),tuple(map(f,a.old)),tuple(map(h,a.high)))
        assert ts.lift(False,J)==b,('lift',z,J,b,ts.lift(False,J))
        assert R((1,2)+z)<=set().union({0,1},*(R((1,2)+v)for v in a.word+a.high),*(R(v)for v in a.old)),('liftr',z)
        for u in a.high:head(u)
        for d in a.word:walk(d)
    for v in cn(y):
        t=open_crown(v,check=False)
        assert f(t)==open_crown(f(v),check=False),('open',v,f(v),t)
        assert R(v)==R(t),('crown',v,t)
        st['atoms']+=1
        for d in checks(t):walk(d)
    st['words']+=1

def run(d,n,seed,mode,lim):
    if mode==9:
        from experimental.high_slice_checks import cases
        source=cases(d,lim,n,seed,False)
    elif mode==8:
        from experimental.bridge_audit import heads
        from full import strong as st0
        source=(crown(st0.least(a)+a,check=True) for a in heads(d,n,seed,lim))
    else:source=(g.invert(b,check=False)for b in pl.cases(d,n,seed,mode)if b and bt_standard(b) and len(tuple(_word(b)))<=lim)
    st=Counter()
    for y in source:
        try:
            if max(R(y))<2:continue
            test(y,-1,st)
            if max(R(y))>2:test(y,max(R(y)),st)
        except Exception:
            print('FAIL',y,flush=True);raise
    print('done',st)
if __name__=='__main__':
    import sys;run(*map(int,sys.argv[1:]))
