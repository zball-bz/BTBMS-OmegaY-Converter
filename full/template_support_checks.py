"""核对根块支撑，真标准性只用原生沿支搜索。"""
from __future__ import annotations
from collections import Counter
from random import Random
from low.native_bt import _word, show_bt, parse_bt
from full.detached_checks import samples
from full.embedding import bt_standard, LIMIT
try:
    from .template_support import ROOT, analyze, decompose, blocks, place, legal, InvalidBlock
except ImportError:
    from template_support import ROOT, analyze, decompose, blocks, place, legal, InvalidBlock


def grow(f,base=0):
    # 添一原子，保持单根、单块的底行边界，筛选其它条件留给 legal。
    n=base+len(f)
    for p in range(max(1,base-1) if base else 1,n):
        yield f+(((p,()),),)
    if not f:return
    c=f[-1]
    if not c:return
    for p in range(c[-1][0]+1):
        yield f[:-1]+(c+((p,()),),)
    q,h=c[-1]
    for g in grow(h,n):
        yield f[:-1]+(c[:-1]+((q,g),),)


def verify_size(depth, target):
    options=[ROOT+(((0,()),),)]
    c=Counter()
    for i in range(2,depth+1):
        new=[]
        for x in options:
            d=x[1:]
            try:s=analyze(d)
            except InvalidBlock:s=None
            c["checked"]+=1
            if s is not None:
                c["valid"]+=1
                assert bt_standard(s.greatest), ("raw",show_bt(x),show_bt(s.greatest))
                assert bt_standard(s.witness), ("witness",show_bt(x),show_bt(s.witness))
                assert len(tuple(_word(s.greatest))) < len(tuple(_word(x)))
                if s.minimum!=ROOT:c["proper"]+=1
            for a in target:
                pred=bool(s and s.allows(a))
                if pred!=bt_standard(place(a,d)):
                    raise AssertionError((show_bt(a),show_bt(x),pred,s))
                c["pairs"]+=1
            if i<depth:
                for t in grow(x):
                    if t<LIMIT and legal(t):new.append(t)
        options=new
    return c


def check_samples(reps, pairs):
    data=[x for x in samples(reps) if len(x)>1 and all(x[1:])]
    terms=set()
    c=Counter()
    for a in data:
        for s in decompose(a):
            d=s.block
            if d in terms:continue
            terms.add(d)
            assert bt_standard(s.greatest)
            assert bt_standard(s.witness)
            if s.minimum!=ROOT:c["proper"]+=1
            if s.minimum!=ROOT and s.minimum!=s.greatest:c["cut"]+=1
            for _,r in s.materials:
                if not bt_standard(r):
                    c["dominated"]+=1
                    assert any(y>r and len(tuple(_word(y)))<len(tuple(_word(r))) for _,y in s.materials)
    c["inputs"]=len(data)
    c["blocks"]=len(terms)
    rng=Random(643089)
    terms=sorted(terms)
    for _ in range(pairs):
        a=rng.choice(data)
        d=rng.choice(terms)
        s=analyze(d,False)
        pred=s.allows(a)
        assert pred==bt_standard(place(a,d)), (show_bt(a),show_bt(ROOT+d),pred)
        c["yes" if pred else "no"]+=1
    return c


if __name__=="__main__":
    target=(ROOT,parse_bt("(0)(1,1)"),parse_bt("(0)(1^(2,1))"),parse_bt("(0)(1^(2,2))"))
    print("short",verify_size(8,target))
    print("sample",check_samples(125,7000))
