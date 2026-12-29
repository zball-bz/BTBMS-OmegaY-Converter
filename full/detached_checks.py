"""任意开放语境里的独立区间与其真实分支。"""
from __future__ import annotations

from collections import Counter
from random import Random
from functools import lru_cache
from low.native_bt import parse_bt, show_bt, bt_step, _prefix, _word
from .embedding import bt_standard

STARTS = (
    "(0)(1^(2,2)(3))", "(0)(1^(2,2)(2))", "(0)(1^(2,2))",
    "(0)(1^(2,1),1^(2))", "(0)(1^(2,1))(2,1,1)",
    "(0)(1^(2,1))(2)", "(0)(1^(2,1))(1^(3,1))",
    "(0)(1^(2,1))(1^(3))", "(0)(1^(2,1))(1,1,1)(3,3)",
    "(0)(1^(2,1))",
)


def relabel(T, delta):
    return tuple(tuple((q+delta, relabel(h, delta)) for q,h in col)
                       for col in T)


def lower(T, start, p):
    root = () if p is None else ((p, ()),)
    def column(c):
        if c == root:
            return ()
        if not c:
            raise AssertionError(("区内空根",start,p))
        return relabel((c,), -start)[0]
    out = tuple(column(c) for c in T)
    if any(z < 0 for a,b,z in _word(out)):
        raise AssertionError(("区间外引用", start,p,show_bt(T)))
    return out


def install(T, start, p):
    root = () if p is None else ((p, ()),)
    return tuple(c if c else root for c in relabel(T, start))


def samples(reps=200):
    rng = Random(472190)
    out = set()
    for formula in STARTS:
        start = parse_bt(formula)
        for _ in range(reps):
            v = start
            for _ in range(rng.randrange(4, 13)):
                v = bt_step(v, rng.choice((0,1,1,2,2,3,4)))
                atoms = len(tuple(_word(v)))
                if atoms > 49:
                    v = _prefix(v, rng.randrange(20,47))
                if v:
                    out.add(v)
                else:
                    break
    return sorted(out)


def windows(f, base=0, into=lambda z:z):
    for i,c in enumerate(f):
        p = None if not c else c[0][0]
        if not c or c == ((p, ()),):
            j = i+1
            if p is None:
                j = len(f)
            else:
                while j<len(f) and f[j] and f[j][0][0]>=p:
                    j += 1
                for d in f[i+1:]:
                    if d and d[0][0]==p and d!=c:
                        raise AssertionError(("首裸以后的同胞",show_bt(f),base,i))
            T = lower(f[i:j], base+i, p)
            def put(w, i=i, p=p):
                return into(f[:i]+install(w,base+i,p))
            yield T, put, p, base+i
        for k,(q,h) in enumerate(c):
            if not h:
                continue
            def up(z, i=i, c=c, k=k, q=q):
                return into(f[:i]+(c[:k]+((q,z),),))
            yield from windows(h, base+i+1, up)


@lru_cache(maxsize=12000)
def standard(t):
    return bt_standard(t)


def verify(reps=150):
    counts = Counter()
    for b in samples(reps):
        counts["samples"] += 1
        for t, put, p, start in windows(b):
            if t == b:
                continue
            if not standard(t) or t>=b:
                raise AssertionError(("非标准或未降",show_bt(b),show_bt(t),p,start))
            parent=put(t)
            if not standard(parent):
                raise AssertionError(("前缀",show_bt(parent)))
            counts["windows"] += 1
            if not t[-1]:
                if not any(bt_step(parent,n)==put(t[:-1]) for n in (0,1)):
                    raise AssertionError(("去末根",show_bt(parent),p,start))
                counts["delete"] += 1
            else:
                for n in (0,1,2):
                    if bt_step(parent,n)!=put(bt_step(t,n)):
                        raise AssertionError(("换步",show_bt(parent),p,start,n))
                    counts["commute"] += 1
    print(dict(counts))


if __name__=="__main__":
    verify()
