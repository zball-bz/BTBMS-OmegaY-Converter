"""把含等额路径的高回返拆成严格匹配之串，定位唯一可能的未满中继。"""
from __future__ import annotations
from collections import Counter

from low.native_bt import _key,parse_bt,show_bt,_word
from experimental import graded_static as g, graded_letters_caps as c,pulse_caps as p
from experimental.graded_preledger import cases
from full.embedding import bt_standard
if __package__:
    from .physical_reverse_checks import cells,b_test,returns,check_root
    from .physical_low_image import check_low
    from .physical_image import supports
else:
    from physical_reverse_checks import cells,b_test,returns,check_root
    from physical_low_image import check_low
    from physical_image import supports

DEMO=(
    '(0)(1^(2,1))(2^(3,2,2))',
    '(0)(1^(2,1),1)(2^(3,1),2)(3^(4,3,3))',
    '(0)(1^(2,2))(2^(3,2),2,1^(3,3))(3^(4,2),3,1^(4,4))(4^(5,4,4))',
)


def ordinary(z,Q,stack):
    i=z.cum.index(Q)
    p0=z.c[i][0]
    r=z.c[i+1][0] if i+1<len(z.c) else -1
    assert p0>r
    u=p0
    while stack[u].send(Q)!=r:
        u=stack[u].send(Q)
        assert u>r
    assert stack[u].tail(Q)==_key((z.c[i+1:],),z.x)
    return stack[u]


def unpaid(x,Q):
    return bool(x.mark and x.mark[1]==Q)


def allowance(x,Q):
    return bool(x.path[x.x] and (x.pure==Q or unpaid(x,Q)
         or (all(c.earlier(w,x.x) for w in Q) and g.port(x.c,x.x,Q) is not None)))


def inspect(t,st):
    wrong=[];broken=[]
    for z,stack in cells(t):
        b_test(z,stack,st)
        check_root(z,st,False)
        for x,Q,j,late,_ in returns(z,stack):
            if not x.x and Q<=p.BASE:continue
            if Q>p.BASE and allowance(x,Q):continue
            chain=[z]
            while chain[-1].x>x.x:
                chain.append(ordinary(chain[-1],Q,stack))
            assert chain[-1]==x
            chain.reverse()
            marks=[k for k,v in enumerate(chain[1:-1],1) if allowance(v,Q)]
            if Q>p.BASE:
                st['all']+=1
                st['longest']=max(st['longest'],len(chain)-1)
                if len(chain)>2:st['weak']+=1
                if marks:
                    assert marks==[1] and unpaid(chain[1],Q)
                    assert late and x.path[x.x]
                    k=chain[2].cum.index(Q)
                    assert chain[2].c[k][0]==chain[1].x
                    st['intermediate']+=1
                    if len(chain)==3:st['extra']+=1
            if z.key()>=x.key():
                key=tuple(v.x for v in chain)
                wrong.append(key)
                if len(chain)==2 or len(chain)==3 and marks:broken.append(key)
    assert bool(wrong)==bool(broken)
    return tuple(broken)


def demo():
    for line,expected in zip(DEMO,((0,1),(0,1,2),(1,2,3))):
        u=parse_bt(line)
        failures=inspect(u,Counter())
        assert failures==(expected,)
        b=g.upper(u,True)
        assert g.upper(b)==u and supports(b) and not bt_standard(b)
        w=((),)+g.low(u[1:])
        check_low(w,Counter())
        print(line,failures[0],show_bt(b))


def audit(d=2,n=200,seed=517,mode=0,limit=100):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        u=g.upper(b)
        try:assert not inspect(u,st)
        except Exception:
            print('failed',show_bt(b),show_bt(u),flush=True);raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    if len(sys.argv)==1:demo()
    else:print(audit(*map(int,sys.argv[1:])))
