"""升层判据独立校验。"""
from __future__ import annotations
from full.detached_checks import samples
from collections import Counter
from random import Random
if __package__:
    from .template_promote import ts,tw,gt,Layer,admits,promote,install,reduced
    from .template_rebase import encode,is_epsilon
    from .template_support_checks import grow
else:
    from template_promote import ts,tw,gt,Layer,admits,promote,install,reduced
    from template_rebase import encode,is_epsilon
    from template_support_checks import grow
from low.native_bt import show_bt


def check_short(max_size=10):
    layer=[ts.ROOT+(gt.HEAD,)]
    counts=Counter()
    for n in range(3,max_size+1):
        nxt=[]
        for t in layer:
            d=t[1:]
            try:s=ts.analyze(d)
            except ts.InvalidBlock:s=None
            a=admits(d)
            assert a==(s is not None), (show_bt(t),a)
            counts["yes" if a else "no"]+=1
            if n<max_size:nxt.extend(y for y in grow(t) if y[1]==gt.HEAD and ts.legal(y))
        layer=nxt
    return counts


def check_real(reps=200):
    ds=sorted({d for t in samples(reps) if is_epsilon(t) for d in encode(t)})
    counts=Counter()
    prev=None
    for d in ds:
        assert admits(d),show_bt(ts.ROOT+d)
        g=promote(d)
        assert install(g)==d
        if prev is not None:
            assert tw.compare(prev,g)<0,(prev,g)
        prev=g
        counts["real"]+=1
        if any(w.kids for w in tw.names(g)):
            counts["mixed"]+=1
    return counts


def check_splice(n=1500):
    pool=[t for t in samples(50) if is_epsilon(t)]
    ds=sorted({d for t in pool for d in encode(t)})
    gs=sorted({t for t in pool if set(tw.names(tw.code(t)))})
    es=ds[:64]+ds[::9]+ds[-10:]+[(gt.HEAD,), (gt.HEAD,gt.MIX)]
    rng=Random(21872)
    counts=Counter()
    for j in range(n):
        base=tw.code(rng.choice(gs))
        labels=sorted(set(tw.names(base)))
        tab=set()
        while len(tab)<len(labels):
            k=rng.choice((0,1,1,2))
            kids=tuple(sorted(rng.choices(es,k=k),reverse=True))
            v=rng.choice((ts.ROOT,((),()),(),rng.choice(pool)))
            if kids or v:
                tab.add(Layer(kids,v))
        g=tw.relabel(base,dict(zip(labels,sorted(tab))))
        d=install(g)
        assert promote(d)==g
        pred=all(e<d for w in tab for e in w.kids)
        assert pred==admits(d)
        try:real=ts.analyze(d)
        except ts.InvalidBlock:real=None
        assert pred==(real is not None),(show_bt(ts.ROOT+d),pred)
        counts["yes" if pred else "no"]+=1
    return counts


if __name__=="__main__":
    print(check_short())
    print(check_real())
    print(check_splice())
