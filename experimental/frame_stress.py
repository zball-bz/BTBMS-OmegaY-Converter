"""主动构造旧次行名与内部动用，分别验许可。"""
from __future__ import annotations
from .frame_rules import *
from random import Random
from functools import cmp_to_key
from . import open_front_checks as edge
from . import closed_front_checks as low


def samples(n,seed=38217):
    rng=Random(seed)
    seeds=list({(1,2,4),(1,2,4,7),(1,2,4,8),(1,2,4,8,16),
                (1,2,4,9),(1,2,4,9,14),(1,2,4,9,14,15),
                (1,2,4,9,14,15,17),(1,2,4,8,13,14)})
    cores=[yy.code(t,check=False)for t in sorted(seeds)]
    small_f=[w for w in cores if not tuple(yy.names(w))]
    def forest(a):return tuple(sorted(a,key=cmp_to_key(lambda x,y:trees(False,y,x))))
    def plain():
        return rng.choice(((),(),(1,),s.epsilon(False,0)))
    def zone(S,k,d):
        if d==0:return Packet((),plain()or(1,))
        terms=[]
        for _ in range(rng.choice((0,1,1,2))):
            c=rng.randint(0,k)
            x=make(S,c,d-1)
            terms.append(x)
        return Packet(forest(terms),plain()if terms else(1,))
    def make(S,k,depth):
        j=k//2
        if not k%2:
            a=rng.choice(cores)if depth else rng.choice(small_f)
            table={}
            for w in set(yy.names(a)):
                if j>0:table[w]=zone(S[:j],k-1,depth)
                else:table[w]=Packet((),plain()or(1,))
            f=yy.relabel(a,table)
            return Tree(Tip(k,f))
        r=rng.choice(route(S,j))
        pre=S[:j]+(Tip(k,(r,())),)
        hi=[]
        if depth:
            hi=[make(pre,rng.choice((k+1,k+2)),depth-1)
                    for _ in range(rng.choice((0,1,1,2)))]
        start=Tip(k,(r,forest(hi)))
        u=zone(S[:j]+(start,),k,depth//2)if depth and rng.randrange(4)==0 else EMPTY
        return Tree(start,u)
    for _ in range(n):
        root=make((),1,rng.randrange(3,7))
        yield (root,)


def stress(n=15000,seed=38217):
    from low.native_bt import show_bt
    c=Counter()
    f=get(False)
    for g in samples(n,seed):
        try:y=build(False,g)
        except ValueError:continue
        if y>=Y1 or not all(v>4 for v in y[1:])or unpack(False,y)!=g:continue
        a=dc.tree(False,y).head
        if a!=y:continue
        if s.last_bare(False,a):continue
        if not s.py.level_word((1,2)+a) and s.py.internal((1,2)+a):continue
        try:
            audit(False,y,c)
            ok=True
        except ValueError:ok=False
        valid=s.py.internal((1,2)+y)
        if valid!=ok:
            print('rule',g,y,'true',valid)
            if not ok:audit(False,y,c)
            raise ArithmeticError("规则与实际不一致")
        if valid:
            c['ok']+=1
            b=translate(y)
            assert build(True,unpack(True,b))==b
            assert translate(b,True)==y
            audit(True,b,c)
            continue
        c['no']+=1
        try:
            z=tuple(f.tree(t,1)for t in g)
            b=build(True,z)
            dc.least(True,b)
        except (ValueError,s.Missing):continue
        if s.stable(True,b):raise ArithmeticError(('bt passed',y,show_bt(((),)+b)))
    return c


if __name__=='__main__':print(stress())
