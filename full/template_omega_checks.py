from collections import Counter
from random import Random
from full.detached_checks import samples
if __package__:
    from .template_omega import *
else:
    from template_omega import *


def go(samples_per=140,count=3000):
    rng=Random(494)
    data=samples(samples_per)
    allsets=sorted({e for t in data if len(t)>1 and all(t[1:]) for e in ts.blocks(t) if proper(e)})
    c=Counter();fail=Counter()
    for i in range(count):
        d=rng.randrange(5) if i%3 else 0
        es=tuple(sorted(rng.choices(allsets,k=rng.randrange(1,4)),reverse=True))
        v=rng.choice(data) if rng.randrange(3)==0 else ()
        t=single(d,es,v)
        pred=test(d,es,v,False)
        actual=bt_standard(t)
        if pred!=actual:
            key='FP' if pred else 'FN'
            fail[key]+=1
            if fail[key]<8:print(key,show_bt(t),d,tuple(show_bt(ts.ROOT+e) for e in es),show_bt(v),flush=True)
        if actual:
            assert split(t)==(d,es,v)
        c[pred,actual]+=1
    print(c,fail)



def multi(n=2000):
    rng=Random(4431)
    values=samples(50)
    pool=sorted({e for t in values if len(t)>1 and all(t[1:]) for e in ts.blocks(t) if proper(e)})
    low=pool[:40]
    c=Counter()
    for j in range(n):
        entries=[]
        for k in range(rng.randrange(1,5)):
            d=rng.choice([0,0,0,1,2,4,8])
            es=tuple(sorted(rng.choices(rng.choice([pool,low]),k=rng.randrange(0,3)),reverse=True))
            v=rng.choice(values) if rng.randrange(5)<2 else ()
            entries.append((d,es,v))
        entries=tuple(sorted(entries,key=lambda p:plug(*p),reverse=True))
        u=column(entries)
        if not u[0][1]:continue
        try:
            a=min_charge(entries,check=False)
        except ts.InvalidBlock:a=None
        b=bt_standard(ts.ROOT+(u,))
        if b!=(a==ts.ROOT):
            print("BAD",show_bt(ts.ROOT+(u,)),a,b,flush=True);return
        if j<160:
            try:v=ts.analyze((u,)).minimum
            except ts.InvalidBlock:v=None
            if a!=v:
                print("DIFF",show_bt(ts.ROOT+(u,)),a,v);return
        c['single' if b else 'late' if a else 'invalid']+=1
    print(c)


def fronts(n=750):
    rng=Random(89451)
    values=samples(60)
    ds=sorted({e for t in values if len(t)>1 and all(t[1:]) for e in ts.blocks(t) if proper(e)})
    hs=sorted(set(peel_all(e)[0] for e in ds))
    c=Counter()
    for i in range(n):
        h=rng.choice(hs)
        es=tuple(sorted(rng.choices(ds,k=rng.randrange(3)),reverse=True))
        v=rng.choice(values) if rng.randrange(2) else ()
        t=join_all(h,es,v)
        try:z=support_all(t)
        except ts.InvalidBlock:z=None
        try:y=ts.analyze(t).minimum
        except ts.InvalidBlock:y=None
        if y!=z:
            print("BAD",h,es,v,show_bt(ts.ROOT+t),z,y,flush=True);return
        c['ok' if y else 'bad']+=1
    print(c,flush=True)


def test_codes(n=1200):
    rng=Random(94246)
    data=samples(30)
    ds=sorted({e for t in data if len(t)>1 and all(t[1:]) for e in ts.blocks(t) if proper(e)})
    c=Counter();last=None
    for j in range(n):
        rows=[]
        for z in range(rng.choice((1,1,2,3))):
            es=tuple(sorted(rng.choices(ds,k=rng.randrange(4)),reverse=True))
            v=rng.choice(data)
            d=rng.choice((0,1,2,4,8,13))
            rows.append((d,es,v))
        rows=tuple(sorted(rows,key=lambda e:plug(*e),reverse=True))
        u=column(rows)
        if not u[0][1]:continue
        q=form(rows)
        assert unform(q)==rows
        assert open_column(u)==rows
        if last is not None:
            p,r=last
            assert compare(p,q)==int(r>u)-int(r<u)
        last=q,u
        if all(e<(u,) for _,es,_ in rows for e in es):
            b=ts.ROOT+(u,)
            actual=bt_standard(b)
            pred=max(supports(q).values(),default=())<b
            assert actual==pred,(b,pred)
            c["guard_yes" if pred else "guard_no"]+=1
        c["normal"]+=1
    print(c)


if __name__=="__main__":
    go(count=500)
    multi(300)
    fronts(300)
    test_codes(350)
