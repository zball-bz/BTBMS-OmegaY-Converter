"""原生抽样、双裸化、严格支撑和逆查。"""
from random import Random
from collections import Counter
from full.detached_checks import samples
from full.embedding import bt_standard
from experimental.fan_epsilon import is_epsilon
from low.native_bt import _word, show_bt
if __package__:
    from . import template_rebase as r, template_y_weak_epsilon as ep
else:
    import template_rebase as r, template_y_weak_epsilon as ep


def check(reps=120, pairs=2000):
    rng=Random(2947)
    counts=Counter()
    prev=()
    ts=sorted(t for t in samples(reps) if is_epsilon(t))
    words=[]
    ds=set()
    for t in ts:
        c=r.encode(t)
        assert prev<c and r.permits(c) and r.permits_leaves(c) and r.decode(c)==t,show_bt(t)
        assert r.leaves_of_word(c)==set(ep.support(ep.code(t,"bt"),"bt")),show_bt(t)
        h,v=r.split(t)
        if h!=r.ROOT:
            x=r.hat(h)
            assert r.analyze(x).minimum==h
            counts["high"]+=1
            if v and x<v[0]:
                counts["absorbed"]+=1
                assert r.analyze(v[0]).minimum==h
        ds.update(c)
        words.append(c)
        counts["inputs"]+=1
        prev=c
    for d in ds:
        assert r.needed_from_leaves(d)==r.needed(d)
        for e in r.needed(d):
            assert len(tuple(_word(e)))<len(tuple(_word(d)))
        if r.letter_leaves(d):
            counts["leaves"]+=1
        if r.needed(d):
            counts["needed"]+=1
    counts["letters"]=len(ds)
    ds=sorted(ds)
    for _ in range(pairs):
        w=rng.choice(words)
        d=rng.choice(ds)
        if rng.randrange(2):
            w=tuple(z for z in w if z>=d)
        w+=(d,)
        a=r.permits(w)
        assert a==r.permits_leaves(w)
        if a:
            t=r.decode(w)
            assert r.encode(t)==w and bt_standard(t)
        counts["allowed" if a else "refused"]+=1
    return counts


if __name__=="__main__":
    print(check())
