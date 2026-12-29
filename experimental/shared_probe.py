"""共享高根先前及以后的专用对。"""
from experimental.pocket_insert import Replay,one,local,private
from full import weak_y as w


def anchor(p,q):
    return w.root(p.es[q+1][q])


def test(d,t,path):
    p=Replay.shared(d,t,4)
    p.allocate(6)
    p.fire(1,6,one(1,d+1))
    c=6
    assert sorted(p.bags)==[2,4,7,9,11,13]
    p.fire(2)
    c+=1
    s=2
    assert p.es[c][s]>=w.extend(one(1,d+1),s,d)
    q=next(i for i in p.bags if i>c)
    p.add(q,path)
    old=q+2
    assert p.bags[old]==t and anchor(p,q)==anchor(p,old)==c
    p.fire(old)
    nx=old
    old+=1
    assert nx in p.plain()
    assert p.es[old][nx]>=w.extend(one(c,d+1),nx,d)
    p.fire(c,old,one(c,d+1))
    cc=old
    qlast=next(z for z in p.bags if z>cc and p.bags[z]==t)
    p.add(qlast,path)
    assert anchor(p,qlast)==cc
    assert p.es[cc][s]>=w.extend(one(1,d+1),s,d)
    assert p.es[qlast][cc]==one(cc,d+1)
    p.close(nx)
    print(d,t,"R",len(p.y),"Q",len(p.bags),flush=True)


for d in [1,2]:
    test(d,(1,),())
    test(d,(1,2),(2,))
