"""共享源点，交错执行主点准备、材料降标和高根移低。"""
from collections import Counter
from random import Random
from experimental.pocket_insert import Replay,one,local
from experimental.p2_price import bound,raw,entry,critical
from full.normal_y import normalize
from full import weak_y as wy
from low.native_bt import bt_step


def test(n=60):
    c=Counter()
    rng=Random(5139)
    for d in range(1,5):
        for _ in range(n):
            t=rng.choice([(1,),(1,1),(1,2),(1,2,5),(1,2,4,1)])
            p=Replay.shared(d,t,3)
            p.allocate(4)
            p.fire(1,4,one(1,d+1))
            if rng.randrange(2):
                p.add(7,(0,)*(len(t)-1))
                p.fire(7)
                p.fire(4,10,one(4,d+1))
                c['before']+=1
            else:
                p.fire(7)
                p.fire(4,7,one(4,d+1))
                x=rng.choice([i for i in p.bags if i>4])
                p.add(x,(0,)*(len(t)-1))
                c['after']+=1
            p.close(rng.choice([i for i in p.plain() if i<p.marker]))
            c['length']=max(c['length'],len(p.y))
            for i in p.bags:
                assert local(p.es,i)[0][1]<i
                c['kept']+=1
        print(d,c,flush=True)
    for d in range(1,9):
        b=bound(d)
        z=critical(d)
        y=(1,)
        w=((),)
        assert normalize(z)==(1,d+3,z[3]-z[2],z[3]-z[2]+1)+z[1:]
        for j in range(6):
            y=raw(d,y)
            w=entry(d,w)
            assert y==wy.step(z,j,check=False)
            assert bt_step(b,j)<w<bt_step(b,j+1)
            c['branches']+=1
    return c


if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))
