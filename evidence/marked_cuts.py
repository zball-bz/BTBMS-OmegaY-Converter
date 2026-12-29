from full.marked_cuts import locate,start,replace
from full import calibrated as ca, weak_y as w
from experimental.diagonal import Point
from low.native_bt import show_bt,bt_step
from full.embedding import bt_standard
from random import Random
from collections import Counter
def check(n):
    rng=Random(48)
    counts=Counter()
    for i in range(n):
        m=rng.randint(1,5)
        k=rng.randrange(0,4)
        v=tuple(sorted([k]+[rng.randint(k,5)for _ in range(m-1)],reverse=True))
        z=start(v)
        if k:
            for _ in range(rng.randint(0,3)):z=z.change(rng.randint(0,z.marks[-1]))
            if rng.random()<.5:z=replace(z,tail=tuple(sorted((rng.randint(0,z.marks[-1])for _ in range(rng.randint(2,5))),reverse=True)))
            elif rng.random()<.6:z=replace(z,bare=rng.randint(1,4))
        else:z=replace(z,bare=rng.randint(1,4))
        if not z.tail and rng.random()<.33:z=z.limit()
        for bt in [False,True]:
            f=bt_step if bt else w.step
            x=z.at(bt)
            try:
                assert (bt_standard if bt else w.standard)(x)
                base,h=ca.locate(bt,x)
                assert base==Point(v) or (v==(0,) and z.tip and base==Point(v,1))
                assert locate(bt,x,v,verify=True)[2]
                counts['terms']+=1
                for j in range(rng.randint(0,6)):
                    x=f(x,rng.randint(0,2))
                    if not x or len(x)>20:break
                    base,h=ca.locate(bt,x)
                    if base.copies or not base.levels:break
                    a,b,e=locate(bt,x,base.levels,verify=True)
                    assert locate(not bt,a.at(not bt),base.levels,verify=True)[0]==a
                    counts['desc']+=1
            except Exception as ex:
                print('FAIL',z,v,bt,(show_bt(x)if bt else x),flush=True)
                raise
        if i%100==0:print(i,counts,flush=True)
    print(counts)
if __name__=='__main__':check(2000)
