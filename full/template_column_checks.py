from __future__ import annotations
from random import Random
from collections import Counter
if __package__:
    from .template_column import *
    from .template_slots_checks import data
else:
    from template_column import *
    from template_slots_checks import data


def cases(r,d,n):
    out={Name()}
    for t in data(r,d,n):
        for a,f in ep.leaves(t):
            if a:out.add(f)
        for q in [Name(((d-1,t),)),Name(((d,()),(d-1,t)))]:
            if all(not a or z<q for a,z in ep.leaves(t)):out.add(q)
    for i in range(5):
        p=((d,()),)*i
        out.update(Name(p+u)for u in [(),((d-1,A),),((d-1,A),NONE),((d-1,A),NONE,NONE),((d-1,A),(0,old(0)))])
    return out


def verify(n=96):
    r=Random(731)
    s=set()
    for d in range(1,5):s.update(cases(r,d,n))
    c=Counter();prev=[(),()]
    for f in sorted(s):
        pair=[install(bt,f)for bt in (False,True)]
        try:
            for bt,h in enumerate(pair):
                bt=bool(bt)
                assert project(bt,h)==f
                assert h>prev[bt]
                prev[bt]=h
                if len(h)<=98:
                    assert (op.pb.admits if bt else op.py.admits)(h)
                    assert sx.leaves(bt,h)==tuple(sx.epsilon(bt,j)for j in sorted(set(sl.support(f.word()))))
                    c['native']+=1
            assert read_compact(compact(f))==f
            if len(pair[0])<70:
                assert sx.stable(False,pair[0])==sx.stable(True,pair[1])
                if not sx.stable(False,pair[0]):
                    for bt in [False,True]:
                        z=translator(bt,check=False).head(pair[bt])
                        assert z==pair[not bt],(bt,z,pair)
                    c['special']+=1
                if c['both']%17==0:
                    y=true_word(False,f);b=true_word(True,f)
                    assert from_true(False,y)==from_true(True,b)==f
                    h=pair[0]
                    if sx.last_bare(False,h):h=h[:-1]+(h[-1]-1,)
                    assert single_code(h)==op.dc.decode(False,(h,))
                    assert translator(False,check=False).value(y)==b
                    assert translator(True,check=False).value(b)==y
                    c['whole']+=1
            c['both']+=1
        except Exception:
            print('fail',f,pair[0],flush=True);raise
    return c


def tall(d=10**100,n=8,whole=False):
    x=high((d-2,(A,A)),(d-2,A), (1,0), (0,2))
    for i in range(n):x=high((d-1,(x,A)),(d-1,A),(d-2,1))
    f=Name(((d,()),(d-1,(x,x)),(d-2,x)))
    h=install(False,f)
    assert project(False,h)==read_compact(compact(f))==f
    if whole:
        y=true_word(False,f)
        assert wy.standard(y)
        assert from_true(False,y)==f
        return len(h),max(h).bit_length(),len(y),max(y).bit_length()
    return len(h),max(h).bit_length()


if __name__=='__main__':
    print(verify(),flush=True)
    print(tall())
