"""虚高门真实取回一枚旧号，在任意层截尾并补任意多列。"""
from __future__ import annotations
from collections import Counter
from low.native_bt import _word,show_bt
from experimental import graded_static as g,pulse_caps as p
from full.embedding import bt_standard

if __package__:
    from .physical_inverse_steps import visit
    from .physical_reverse_checks import scan
    from .physical_image import supports
else:
    from physical_inverse_steps import visit
    from physical_reverse_checks import scan
    from physical_image import supports


def terms(d,k,r,l):
    if d<1 or k<0 or r<1 or l not in (1,2):raise ValueError
    def pure(v):return (((v,()),(v,())),)*d
    def E(v,u,t,i,m=1):
        c=((v,()),)+(((u,E(v+d,u,t-1,i,m)),) if t else ((i,()),)*m)
        return pure(v)[:-1]+(c,)
    def a(v):
        return ((1,E(v,0,0,0)),(1,()),(0,pure(v)))
    def b(v):
        return ((v-1,E(v,0,0,0)),(v-1,()),(v-1,()))
    def chain(u,n,all):
        for j in range(r+1 if all else 1):
            v=u+1+j
            G=E(v,u,k+1,u)
            H=E(v,u,k,1,n)
            yield ((v-1,G),)*j+((u,G),)*(r-j)+((u,H),)
    begin=((),((0,pure(1)),))
    U=begin+(a(2),b(3))+tuple(chain(3,l,True))
    def rolled(all):
        V=begin+(b(2),)+tuple(chain(2,1,all))
        if l==1:return V
        y=len(V)
        return V+(a(y),b(y+1))+tuple(chain(y+1,2,all))
    return rolled(False),rolled(True),U


def check(d,k,r,l,st):
    B,T,U=terms(d,k,r,l)
    assert bt_standard(B)
    assert g.wave(B,None,False)==T
    assert g.post(T)==U
    scan(U,Counter())
    count=Counter()
    assert visit(U,count)==T
    assert g.wave(T,None,True)==B
    assert supports(B)
    assert count['moves']==count['nominal_old_inside']==count['old_move_repair']==1
    if l==2 or k:
        assert count['max_hits']==r+1
    st['words']+=1
    st['old_inside']+=count['nominal_old_inside']
    st['all_hits']+=count['all_hits']
    st['max_hits']=max(st['max_hits'],count['max_hits'])
    st['max_atoms']=max(st['max_atoms'],len(tuple(_word(U))))


def audit(d=3,k=4,r=5):
    st=Counter()
    for a in range(1,d+1):
        for t in range(k+1):
            for j in range(1,r+1):
                for n in (1,2):
                    try:check(a,t,j,n,st)
                    except Exception:
                        print('failed',a,t,j,n,flush=True)
                        raise
    return dict(st)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='show':
        for term in terms(*map(int,sys.argv[2:])):print(show_bt(term))
    else:print(audit(*map(int,sys.argv[1:])))
