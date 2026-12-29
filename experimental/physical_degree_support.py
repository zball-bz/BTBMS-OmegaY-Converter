"""检查 Y 记录次数、全格次数和 BT 级别的相邻界，同时核对入账紧前正次。"""
from __future__ import annotations
from collections import Counter
from contextlib import contextmanager
import sys

from low.native_bt import _word,show_bt
from full import grades as gr,grade_order as go,grade_order_y as gy,weak_y as w
from full.embedding import bt_standard
from experimental import graded_letters as g,graded_preledger as pl
if __package__:
    from .physical_levels import scale
else:
    from physical_levels import scale


def levels(b):
    return {0,1}|{(u+1)//2 for u in go.marks(gr.encode(b,check=False))}


def cap(h):
    d,t=g.split(h)
    return d+int(t!=g.EMPTY)


def degrees(h):
    return {v for _,v in w.pairs(h)}


def record_degrees(y):
    return set(gy.slots(gy.encode(y,check=False)))|{0,1}


def actual_degrees(y):
    return {0,1}|{k for C in w.encode(y,check=False) for h in C for _,k in w.pairs(h)}


def compare(y,b,st,tag):
    V=actual_degrees(y)
    R=record_degrees(y)
    H=levels(b)
    assert R<=H|{d+1 for d in H},('record',tag,y,show_bt(b),V,R,H)
    assert V<=R|{d-1 for d in R},('floor',tag,y,show_bt(b),V,R,H)
    st[tag]+=1
    st[tag+'_plus']+=not R<=H
    st[tag+'_floor']+=R!=V
    st['max_degree']=max(st['max_degree'],max(V|H))


def witness(h):
    J=()
    for q,d in w.pairs(h):
        if d>=2:
            yield d,w.extend(J,q,d-1)
        J=w.extend(J,q,d)


def support(r):
    return {0,1}|{cap(h) for _,h in r}


def assert_h(h,S,tag,st):
    assert degrees(h)<=S|{d+1 for d in S},(tag,h,S)
    st[tag]+=1
    st[tag+'_new']+=not degrees(h)<=S


def check_axis(axes,fees,st):
    assert len(axes)==len(fees)
    history={}
    for i,(h,F) in enumerate(zip(axes,fees)):
        assert i==0 or axes[i-1]<h
        bound=w.degree(h)
        if not bound and len(h)>2:
            bound=h[-3][-1]
        if bound:
            assert all(cap(b)<=bound for b in F),('charge',h,bound,tuple(cap(b)for b in F))
        for d,pred in witness(h):
            assert pred in history,('history',h,pred,axes)
            j=history[pred]
            assert fees[j]==(g.up(d-1),),('paid',h,pred,fees[j])
            for paid in fees[j+1:i+1]:
                assert all(cap(b)<=d for b in paid),('between',h,d,paid)
            st['prefix']+=1
            st['interior']+=d!=w.degree(h)
        history[h]=i
    st['axis']+=len(axes)


def table(a,q,stop):
    for fresh,low,m in g.spaces(a,q):
        if low>stop:return
        yield low
        if fresh:
            t=1
            while m is None or t<=m:
                h=g.high_event(low,t)
                if h>stop:return
                yield h
                t+=1


@contextmanager
def trace(st,stack):
    """只读关键调用已经发生的实参和返回值，不改写核心程序。"""
    call=g.allocate.__code__
    pay=g.grant.__code__
    old=sys.getprofile()
    def inspect(F,event,out):
        if event!='return' or not stack:
            return
        frame=F.f_code
        if frame is call and out is not None:
            axes,fees,*_=out
            check_axis(axes,fees,st)
        elif frame is pay:
            parent=F.f_back
            if parent is None:return
            ctx=F.f_locals
            h=ctx['h'];q=ctx['q']
            if parent.f_code is call:
                m=parent.f_locals
                assert all(e in m['lookup'] for e in table(ctx['a'],q,h)),('inclusion',q,h,m['axes'])
                assert_h(h,support(m['r']),'physical',st)
            elif parent.f_code is g.put_y.__code__:
                assert_h(h,support(parent.f_locals['r']),'override',st)
            elif parent.f_code is g.emit_shared.__code__ and parent.f_back.f_code is g.put_y.__code__:
                assert_h(h,support(parent.f_back.f_locals['r']),'shared',st)
            else:
                assert_h(h,stack[-1],'writing',st)
    sys.setprofile(inspect)
    try:
        yield
    finally:
        sys.setprofile(old)


class Watch(g.Front):
    def __init__(self,st):
        super().__init__(True,check=False)
        self.paths=[]
        self.st=st

    def resolve(self,bt,h):
        t=g._decode(h)
        self.paths.append(levels(t))
        try:
            out=super().resolve(bt,h)
            compare((1,2)+out,t,self.st,'direct')
            return out
        finally:
            self.paths.pop()

    def head(self,h):
        out=super().head(h)
        compare((1,2)+out,((),)+h,self.st,'head')
        return out


def verify(t,a,st):
    try:
        with trace(st,a.paths):
            y=a.value(t)
        compare(y,t,st,'word')
        assert w.standard(y)
    except Exception:
        print('failed',show_bt(t),flush=True)
        raise


def audit(d=2,n=70,seed=91,mode=0,space=1,limit=18):
    st=Counter();a=Watch(st)
    for t in pl.cases(d,n,seed,mode):
        if not t or len(t)<2 or not bt_standard(t) or len(tuple(_word(t)))>limit:
            continue
        if space>1:
            Z=gr.encode(t,check=False)
            t=gr.decode(scale(Z,{x:i*space for i,x in enumerate(sorted(levels(t)))}),check=True)
        verify(t,a,st)
    return dict(st)


def from_y(d=10,n=200,seed=764,lim=10):
    from experimental.high_slice_checks import cases
    st=Counter();a=Watch(st)
    for y in cases(d,lim,n,seed,False):
        t=g.predict(y,check=False)
        verify(t,a,st)
        assert a.value(t)==y
    return dict(st)


THREE = (1,9,164,3726,3728,3729,1,6,51,52,2,8,59,104,111)


def inverse(code, *, check=True, trace=None):
    """BT 次数表一次压到相邻差至多四，唯一的核心调用以后才插回次数。"""
    S=sorted({0,1}|{(u+1)//2 for u in go.marks(code)})
    f={0:0}
    cuts=[]
    for i,j in zip(S,S[1:]):
        f[j]=f[i]+min(j-i,4)
        if j-i>4:cuts.append((f[i]+2,j-i-4))
    v=scale(code,f)
    b=gr.decode(v,check=True)
    y=g.invert(b,check=check)
    A=w.encode(y)
    if trace is not None:trace.update(short=y,cuts=tuple(cuts))
    if not cuts:return y
    used={0,1}|{k for C in A for h in C for _,k in w.pairs(h)}
    assert all(a not in used for a,m in cuts)
    def up(k):
        return k+sum(m for a,m in cuts if k>=a)
    raw=tuple(tuple(tuple((tag,r,up(k)) for tag,r,k in h) for h in C) for C in A)
    out=w.decode(raw,check=True)
    if check:
        assert w.encode(out)==raw
    return out


def sharp():
    from experimental import grade_gap as gg
    a=gr.encode(g.predict(THREE))
    assert gg.b_levels(a)=={0,1,4,5,6,7}
    assert actual_degrees(THREE)=={0,1,2,3,4,6,7}
    assert record_degrees(THREE)=={0,1,2,4,6,7}
    short=gg.move_bt(a,lambda t:t-(t>=4))
    assert actual_degrees(g.invert(gr.decode(short)))=={0,1,2,3,5,6}
    b=gg.move_bt(a,lambda t:t+(t>=4))
    y=inverse(b)
    assert g.predict(y)==gr.decode(b)
    assert actual_degrees(y)=={0,1,2,4,5,7,8}
    return gg.format_bt(a),y


def spread(d=2,n=90,seed=523,amount=99,limit=18):
    from experimental import grade_gap as gg
    st=Counter()
    for t in pl.cases(d,n,seed,0):
        if not t or len(t)<2 or not bt_standard(t) or len(tuple(_word(t)))>limit:
            continue
        A=gr.encode(t)
        vals=sorted(gg.b_levels(A))
        f={0:0,1:1}
        for i,v in enumerate(vals[2:],1):
            f[v]=v+amount*i
        Z=scale(A,f)
        trace={}
        try:
            y=inverse(Z,check=False,trace=trace)
            assert gg.predict(y,check=False)==Z
            assert w.standard(y)
            st['inputs']+=1
            st['big']+=bool(trace['cuts'])
            st['max_width']=max(st['max_width'],len(y))
            st['positions']+=len(trace['cuts'])
        except Exception:
            print('failed',show_bt(t),f,flush=True)
            raise
    return dict(st)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='sharp':
        print(sharp())
    elif len(sys.argv)>1 and sys.argv[1]=='spread':
        print(spread(*map(int,sys.argv[2:])))
    elif len(sys.argv)>1 and sys.argv[1]=='y':
        print(from_y(*map(int,sys.argv[2:])))
    else:
        print(audit(*map(int,sys.argv[1:])))
