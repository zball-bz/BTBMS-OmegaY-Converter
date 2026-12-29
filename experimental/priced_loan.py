from .priced import *
from .open_front_checks import samples
from .closed_front_checks import words
from random import Random
from collections import Counter


def series(n,seed=4917):
    rng=Random(seed)
    pool=sorted(set(samples(120,seed))|set(words(120,seed)))
    heads=[yy.code((1,2)+h,check=False)for h in pool if dc.tree(False,h).head==h]
    heads=[g for g in heads if isinstance(g[-1],yy.Weak)]
    costs=[(1,)*i for i in range(1,7)]+[(1,2),(1,2,1),s.epsilon(False,0),s.epsilon(False,1)]
    empty=Tree(Tip(0,(1,2,4)))
    g0=Tree(Tip(1,(((0,()),),())))
    for i in range(n):
        donor,holder=sorted(rng.choices(costs,k=2))
        g=rng.choice(heads)
        slot=Tree(Tip(3,(((1,donor),),())))
        src={}
        for z in yy.names(g):src[z]=Packet((rng.choice((g0,empty)),),())
        src[g[-1].name]=Packet((slot,),())
        child=Tree(Tip(4,yy.relabel(g,src)))
        next=Tree(Tip(3,(((1,holder),),(child,))))
        first=Tree(Tip(3,(((1,holder),),())),Packet((next,),()))
        a=Tree(Tip(1,(((0,()),),(first,))))
        yield (a,),donor,holder


def run(n=3500,seed=4917):
    c=Counter();labels={}
    for g,d,h in series(n,seed):
        try:y=build(False,g)
        except Exception as e:
            print(g);raise
        if not s.stable(False,y)or y>=Y1:continue
        if unpack(False,y)!=g:c["noncanonical"]+=1
        try:
            t=translate(y)
            assert translate(t,True)==y
        except Exception:
            print('fail',y,g,d,h,flush=True);raise
        labels[y]=t
        c['n']+=1
        if d<h:c['loan']+=1
    assert [labels[x]for x in sorted(labels)]==sorted(set(labels.values()))
    return c


if __name__=='__main__':print(run())
