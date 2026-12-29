"""两栈价重放的回归族。每一项单独核验原生标准性，不依赖拟合秩。"""
from collections import Counter
from low.native_bt import _copy, show_bt
from full.embedding import bt_standard
from experimental import graded_letters as a, graded_letters_caps as g


def pair(d=1,j=1,k=2,m=2,l=1,gap=1,extra=0):
    assert d>=l>=1 and min(j,k,m,extra)>=0 and gap>=1
    top=g.K(1,1)*(d+gap)+g.K(1,0)
    u=d+3
    h=g.K(2,2)*d+(((2,()),(0,g.K(u,u)*j+g.K(u,0)))+((0,()),)*k,)+g.K(2,0)*extra
    v=g.K(3,3)*l+g.I(3)
    z=((2,_copy(h,2,1)),(2,v),(2,g.K(3,2)))+((2,()),)*m
    b=((),((0,top),),((1,h),),z)
    y=((2,_copy(h,2,2)),(2,_copy(v,3,1)))
    return b,b+(y,)+_copy((z,),2,2)


def family(limit):
    for d in range(1,limit+1):
        for j in range(d+1):
            for k in (1,2,3):
                for l in range(1,d+1):
                    for gap in (1,2,3):
                        for extra in (0,1):
                            yield from pair(d,j,k,2,l,gap,extra)


def audit(limit=0,full=1):
    st=Counter()
    for t in pair() if not limit else family(limit):
        if not bt_standard(t):
            st['outside']+=1
            continue
        try:
            u=g.inflate(t)
            assert g.deflate(u)==t
            if full and not st['eligible']%full:
                y=a.invert(t)
                assert a.predict(y)==t
                st['both']+=1
                st['maximum']=max(st['maximum'],len(y))
        except Exception:
            print('failure',show_bt(t),flush=True)
            raise
        st['eligible']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
