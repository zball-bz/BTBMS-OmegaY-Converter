"""实付款列表遗漏的唯一保护项。两个实例均满足其它全部条件。"""
from __future__ import annotations
from collections import Counter
from low.native_bt import parse_bt,show_bt
from experimental import graded_static as g, graded_letters_caps as c,pulse_caps as p
from full.embedding import bt_standard
if __package__:
    from .physical_reverse_checks import Outside,cells,b_test,check_root,scan
else:
    from physical_reverse_checks import Outside,cells,b_test,check_root,scan


def L(x,n):
    return (((x,()),(x,())),)*n


def sample(d=2,j=1):
    if not 0<j<d:raise ValueError
    def K(x,u,n):
        return L(x,n)+c.K(x,u)
    U=((),((0,L(1,d+1)),),((1,K(2,0,d)),(1,L(2,d)),(1,L(2,d))),
         ((2,K(3,0,d)),(2,L(3,d)),(2,K(3,1,j-1)),(2,())))
    return U,1,(c.ref(0,d),c.L(d),c.L(j))


def demo(t,x,missing,st):
    failures=[]
    assert bt_standard(t)
    scan(t,Counter(),'native',True)
    for v,S in cells(t):
        b_test(v,S,st);check_root(v,st,True)
        if not v.path[v.x]:continue
        used={h for w,_ in cells(v.body,S+(v,),v.path) for h in w.cum}
        for s in g.local_list((v.c,)+v.body,0,v.x):
            if s==v.pure or g.port(v.c,v.x,s)is None:continue
            j=p._high(v.body,0,v.x,s,v.x+1)
            H=v.body[:j]
            if g.cover(H,v.x,s,v.path)!=H:
                assert s not in used
                failures.append((v.x,s))
    assert failures==[(x,missing)]
    try:scan(t,Counter())
    except Outside as e:assert e.args[0]=='fixed'
    else:raise AssertionError('accepted')
    # 删除所有虚拟纯端点后的相应操作；其余保护门不得有真实动作。
    report=[]
    def hit(old,i,q,s,new,a,back):
        report.append((q,s))
    assert g.wave(t,None,False)==t
    assert g.upper(t,True)==t
    out=g.upper(t,False,hit)
    assert report==failures
    assert out!=t and g.upper(out,True)==t
    st['words']+=1


def audit(n=9):
    st=Counter()
    demo(parse_bt('(0)(1^(2,2)(2,2))(2^(3,1),2)'),0,(c.L(1),),st)
    for d in range(2,n+1):
        for j in range(1,d):demo(*sample(d,j),st)
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
