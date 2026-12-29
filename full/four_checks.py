"""枚举四位整行，并独立检查标准性、单调、压缩反读和既有推导。"""
from __future__ import annotations
from collections import Counter
from random import Random
from experimental.graded_trees import Outside
from experimental.three import total,Three
from .four import Four,end,band,w
from .embedding import bt_standard

def run(a=4,check=1,samples=0):
    from convert import _derive
    from experimental.direct_zero import Entry
    rng=Random(97352)
    st=Counter()
    f=()
    for b in range(1,total(a)+1):
        u=end(a,b)
        assert w.standard((1,a,b,u))
        assert not w.standard((1,a,b,u+1))
        points=range(1,u+1)
        if samples:
            points=sorted({j for j in (1,u,u-1,b,b+1,b+2,b+3,a,a+1,a+2,*(rng.randint(1,u) for _ in range(samples)))if 1<=j<=u})
        for c in points:
            q=Four(a,b,c)
            try:
                y=q.y()
                assert w.standard(y)
                assert f<q.form(),(f,q.form())
                f=q.form()
                assert Three(a,b).form()<f
                if b!=total(a):assert f<Three(a,b+1).form()
                t=q.bt()
                assert bt_standard(t)
                assert Four.from_y(y)==Four.from_form(f)==q
                if q.status=='zero':assert f==Entry(a-2,c).form()
                if check:
                    try:v=_derive(False,y)[0]
                    except Outside:
                        assert q.status!='derived'
                        st['unknown']+=1
                    else:
                        assert v==t,(q.y(),v,t)
                        assert _derive(True,t)[0]==y
                        st['overlap']+=1
                st[q.status]+=1
                st['terms']+=1
            except:
                print('bad',a,b,c,q.kind,w.encode(q.y()),flush=True)
                raise
        st['rows']+=1
    print(a,st,flush=True)
    return st

def large(k=9):
    st=Counter()
    for a in (10**k+3,):
        N=total(a);H=N-a+1
        f=()
        for b in (a-1,a+1,a+2,H//2,H-2,H-1,H,H+1,H+2,N):
            top=end(a,b)
            points={b+1,b+2,b+3,(b+top)//2,top-1,top}
            if a+1<b<H:
                r=band(a,b)[0]
                points.update((r-1,r,r+1))
            for c in sorted(j for j in points if 1<=j<=top):
                q=Four(a,b,c)
                assert q.form()>f and Four.from_form(q.form())==q,q
                f=q.form()
                st[q.kind]+=1
                st['hits']+=1
    print(a,st)
    return st
if __name__=='__main__':
    import sys
    if sys.argv[1:2]==['large']:large(*map(int,sys.argv[2:]))
    else:run(*map(int,sys.argv[1:]))
