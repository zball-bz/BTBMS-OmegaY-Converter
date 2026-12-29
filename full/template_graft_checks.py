"""双裸挂接与原生标准性、由头计算的支撑相核对。"""
from random import Random
from collections import Counter
from full.detached_checks import samples
from full.embedding import bt_standard
try:
    from .template_graft import HEAD, solid, star, weak, can_star, can_weak, support_star, support_weak
    from .template_support import ROOT, analyze, place, legal, InvalidBlock
    from .template_support_checks import grow
except ImportError:
    from template_graft import HEAD, solid, star, weak, can_star, can_weak, support_star, support_weak
    from template_support import ROOT, analyze, place, legal, InvalidBlock
    from template_support_checks import grow


def check(attempts=16000):
    g = [ROOT+(HEAD,)]
    es, inputs = [], []
    for i in range(3, 10):
        more = []
        for t in g:
            d = t[1:]
            try:
                x = analyze(d)
            except InvalidBlock:
                pass
            else:
                es.append(d)
                if solid(d):
                    inputs.append((x.minimum, d))
            if i < 9:
                more.extend(y for y in grow(t) if y[1] == HEAD and legal(y))
        g = more
    rng = Random(2441)
    counts = Counter()
    pool = samples(50)
    for j in range(attempts):
        a, f = rng.choice(inputs)
        if j%2:
            e = rng.choice(es)
            d = star(f,e)
            pred = can_star(a,f,e,check=False)
            calc = support_star
            counts["star", pred] += 1
        else:
            e = rng.choice(pool)
            d = weak(f,e)
            pred = can_weak(a,f,e,check=False)
            calc = support_weak
            counts["weak", pred] += 1
        assert pred == bt_standard(place(a,d)), (a,f,e,pred)
        if j < 2000:
            try:
                z = calc(f,e,check=False)
            except InvalidBlock:
                z = None
            try:
                ref = analyze(d).minimum
            except InvalidBlock:
                ref = None
            assert z == ref, (f,e,z,ref)
            counts["support"] += 1
    return counts




def check_wide(attempts=12000):
    if __package__:
        from .template_graft import large_base, wide_gate, wide_star, wide_weak, lower
        from .template_support import blocks
    else:
        from template_graft import large_base, wide_gate, wide_star, wide_weak, lower
        from template_support import blocks
    pool = samples(100)
    starts = sorted({(a[:j],d)
                     for a in pool if len(a)>1 and all(a[1:])
                     for j,d in zip((i for i,c in enumerate(a) if c and c[0][0]==0),blocks(a))
                     if large_base(d)})
    options = sorted({d for a in pool if len(a)>1 and all(a[1:]) for d in blocks(a)
                      if len(d[0])>1 and d[0]==((0,()),)*len(d[0])})
    counts=Counter()
    rng=Random(12257)
    for j in range(attempts):
        a,f=rng.choice(starts)
        if j%2:
            e=rng.choice(options)
            d=wide_star(f,e)
            pred=wide_gate(a,f,e,check=False)
            counts["wide",pred]+=1
            counts["width",len(e[0])]+=1
        else:
            e=rng.choice(pool)
            d=wide_weak(f,e)
            pred=lower(a,d) and e<place(a,d)
            counts["weak",pred]+=1
        assert bt_standard(place(a,d))==pred,(a,f,e,d,pred)
    return counts

def check_recursive():
    if __package__:
        from .template_graft import recursive_minimum, peel
        from .template_support import blocks
    else:
        from template_graft import recursive_minimum, peel
        from template_support import blocks
    c=Counter()
    for d in sorted({d for t in samples(125) if len(t)>1 and all(t[1:]) for d in blocks(t)}):
        assert recursive_minimum(d) == analyze(d).minimum
        c[peel(d)[0]]+=1
    return c


if __name__ == "__main__":
    print(check())
    print(check_wide())
    print(check_recursive())
