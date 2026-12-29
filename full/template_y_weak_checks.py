"""比较全弱区方法与原生相对返回扫描。"""
from collections import Counter
from itertools import product
from random import Random

from full import strong as st, graft_y as gy, ordinal_y as oy
from full.normal_y import normalize
from full.detached_checks import samples
from full.embedding import bt_standard
from experimental import fan_epsilon as fe

if __package__:
    from . import template_y_weak as y, template_y_weak_epsilon as ep
else:
    import template_y_weak as y, template_y_weak_epsilon as ep


def verify_small(length=5, maximum=11):
    c = Counter()
    for k in range(1,length+1):
        for d in product(range(4,maximum+1),repeat=k):
            t = st.BASE+d
            ok = st.standard(t)
            assert y.verify(t) == ok, t
            c["yes" if ok else "no"] += 1
    return c


def valid_data(n, limit):
    rng = Random(339)
    result = set()
    while len(result) < n:
        j = rng.randint(1, limit)
        t = st.BASE + (rng.randint(4, 9),)
        for i in range(j):
            options = [a for a in range(4, min(34, 2*t[-1]+4)) if st.standard(t+(a,))]
            if not options:
                break
            weak = t[-1]+1
            t += (weak if weak in options and rng.randrange(4)==0 else rng.choice(options),)
        result.add(t)
    return sorted(result)


def check_random(data, n=9000):
    rng = Random(6712)
    c = Counter()
    words = [t for t in data if set(y.names(y.thin_code(t)))]
    pool = sorted(set([st.BASE,st.BASE+(5,),st.BASE+(6,),st.BASE+(4,5,7)]
                      + [t for t in data if len(t) <= 9]
                      + [z for t in words for z in y.names(y.thin_code(t))]))
    for t in data:
        g = y.thin_code(t)
        assert y.thin_build(g)==t
        assert y.admissible(g)
        w=rng.choice(data)
        assert y.compare(g,y.thin_code(w)) == int(t>w)-int(t<w)
        c["pairs"]+=1
    for j in range(n):
        t=rng.choice(words)
        g=y.thin_code(t)
        names=sorted(set(y.names(g)))
        change=dict(zip(names,sorted(rng.sample(pool,len(names)))))
        u=y.thin_build(g,change)
        result=y.thin_allows(g,change,check=False)
        assert result==st.standard(u),(t,g,change,u)
        assert y.thin_code(u,check=False)==y.relabel(g,change)
        c["yes" if result else "no"]+=1
        if len(names)>=2:c["distinct"]+=1
    return c


def check_epsilon(side, data, n=250):
    rng=Random(2571)
    c=Counter()
    codes=[]
    actual=st.standard if side=="y" else bt_standard
    for t in sorted(data,key=len)[:n]:
        g=ep.code(t,side)
        assert ep.admissible(g,side), (side,t,g)
        assert ep.realize(g,side,check=False)==t
        assert actual(ep.realize(g,side,ep.finite_leaves(g,side),check=False))
        if ep.support(g,side):c["leaves"]+=1
        c["terms"]+=1
        codes.append((g,t))
    for g,t in codes:
        h,u=rng.choice(codes)
        assert ep.compare(g,h,side)==int(t>u)-int(t<u)
        v=sorted(set(ep.support(g,side))|set(ep.support(h,side)))
        vals=sorted(rng.sample(range(len(v)+4),len(v)))
        f=dict(zip(v,[ep.epsilon(j,side) for j in vals]))
        a=ep.realize(g,side,f,check=False)
        b=ep.realize(h,side,f,check=False)
        assert actual(a) and actual(b) and (t>u)==(a>b) and (t<u)==(a<b)
        c["relabeled_pairs"]+=1
    return c


def cross_cnf():
    from functools import cmp_to_key
    r = Random(3109)
    pool = [(), ((),), ((),()), (((),),), ep.Atom(0), ep.Atom(1), ep.Atom(2)]
    pairs = []
    f = {side:{k:ep.epsilon(k,side) for k in range(3)} for side in ("bt","y")}
    for _ in range(120):
        z = tuple(sorted(r.choices(pool,k=r.randrange(1,4)),key=cmp_to_key(ep.compare_cnf),reverse=True))
        if not ep.valid_cnf(z):
            continue
        b = ep.restore_cnf(z,"bt",f["bt"])
        v = ep.restore_cnf(z,"y",f["y"])
        assert ep.cnf(v,"y") == ep.rename_cnf(z,f["y"])
        assert ep.cnf(b,"bt") == ep.rename_cnf(z,f["bt"])
        assert ep.restore_cnf(ep.cnf(v,"y"),"bt",{f["y"][k]:f["bt"][k] for k in range(3)}) == b
        assert ep.restore_cnf(ep.cnf(b,"bt"),"y",{f["bt"][k]:f["y"][k] for k in range(3)}) == v
        for c,w,t in pairs:
            assert (c<b) == (w<v) == (ep.compare_cnf(t,z)<0)
        pairs.append((b,v,z))
    return len(pairs), len(set(pairs))


def rank_caveat():
    z=(1,2,5)
    w=(1,2,4,5,8,4)
    g=y.thin_code(w,check=False)
    assert y.admissible(g)
    assert not y.verify(w) and not st.standard(w)
    assert oy.log_omega(z)==(1,3) < normalize(w)==(1,3,2,5,4)
    assert normalize(w[:-1])==(1,3)


if __name__=="__main__":
    rank_caveat()
    print("cross-side CNF", cross_cnf())
    print("small",verify_small())
    data=valid_data(800,12)
    print("random",check_random(data))
    yt=[t for t in data if any(y.names(y.thin_code(t)))]
    print("epsilon Y",check_epsilon("y",yt))
    bt=[t for t in samples(50) if fe.is_epsilon(t)]
    print("epsilon BT",check_epsilon("bt",bt))
