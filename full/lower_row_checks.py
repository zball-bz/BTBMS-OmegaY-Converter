"""对不增列、重复第三位和相应的末位极限，独立复算语法、数表与两端回读。"""
from __future__ import annotations
from collections import Counter
from itertools import combinations_with_replacement
from random import Random
from .lower_row import Bundle,Equal,Three,w,gr
from .third_repeat import total
from .embedding import bt_standard
from low.native_bt import bt_step

def samples(a,m,n=0,seed=342):
    top=Three(a,1).top
    if n:
        rng=Random(seed)
        for i in range(n):
            k=rng.randint(2,m)
            yield tuple(sorted((rng.randint(a+2,top)for _ in range(k)),reverse=True))
    else:
        for b in combinations_with_replacement(range(a+2,top+1),m):yield b[::-1]

def sweep(a,m,n=0,route=1,leaf=0):
    from convert import _derive
    st=Counter()
    data={}
    seq=samples(a,m,n)
    for S in seq:
        for k in ([0,1,2,a,a+1] if leaf else [0]):
            u=Bundle(a,S,k)
            y=u.y()
            f=u.form()
            b=gr.decode(f)
            assert w.standard(y) and bt_standard(b)
            assert Bundle.from_form(f)==Bundle.from_y(y)==u,(u,f,Bundle.from_form(f))
            c=w.encode(y)
            for i,x in enumerate(S,2):
                assert c[i]==w.encode((1,a,x))[-1]+((),)*(i-2)
            data[y]=f
            if route:
                assert _derive(False,y)[0]==b and _derive(True,b)[0]==y,(u,y,f)
                st['routed']+=1
            st['cases']+=1
            st['absorbed']+=u.hidden
    assert [data[y]for y in sorted(data)]==sorted(set(data.values()))
    st['distinct']=len(data)
    print(a,m,st,flush=True)
    return st

def repeated(A=9,route=1):
    from convert import _derive
    st=Counter()
    b0=()
    for a in range(3,A+1):
        for b in range(a+1,total(a)+1):
            for m in (2,3,5,0):
                z=Equal(a,b,m)
                y=z.y()
                t=z.bt()
                assert w.standard(y) and bt_standard(t)
                assert b0<z.form()
                assert Equal.read(False,y)==Equal.read(True,t)==z
                if m and a+2<=b<=z.top:assert Bundle(a,(b,)*m).form()==z.form()
                if not m:
                    for n in range(1,5):
                        u=Equal(a,b,n+1)
                        assert w.step(y,n)==u.y()
                        v=bt_step(t,n)
                        if b==a+1:
                            assert u.bt()<v<Equal(a,b,n+2).bt()
                        elif z.name=='crest':
                            assert v==Equal(a,b,n+2).bt()
                        else:assert v==u.bt()
                        st['branches']+=1
                if route:
                    assert _derive(False,y)[0]==t and _derive(True,t)[0]==y,(z,y,t)
                st['inputs']+=1
                b0=z.form()
    print('repeated',st,flush=True)
    return st

if __name__=='__main__':
    import sys
    if sys.argv[1:]:
        if sys.argv[1]=='same':repeated(*map(int,sys.argv[2:]))
        else:sweep(*map(int,sys.argv[1:]))
    else:
        repeated()
        for args in [(3,7),(4,4),(5,3),(6,2),(7,7,600),(10,9,310)]:sweep(*args)

