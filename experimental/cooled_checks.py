"""冷入口的原始分支、给价的严格覆盖、全表读数及真实插入。"""
from random import Random
from collections import Counter
try:from .cooled import *
except ImportError:from cooled import *

def sample(rng,dmax=3,rmax=4):
    d=rng.randint(0,dmax);r=rng.randint(1,rmax)
    P=tuple(sorted((rng.randint(d+1,d+3)for _ in range(rng.randint(0,2))),reverse=True))
    H=plus((),0,d+1)
    a=tuple((H,)*i for i in range(r+2))
    y=w.decode(a)
    A0=plus(H,r,0)
    m=w.decode(a+(tuple(raw.Lookup(a).floor(i,A0)for i in range(r+2)),))[-1]-1
    while True:
        j=rng.randint(y[-1]+2,m)
        v=Thaw(P+(d+1,),r,w.encode(y+(j,),check=False)[-1])
        if v.stop<=r and v.mu<A0 and v.east()[-2]<A0:return v

def check(v,n,rng,st):
    a=raw.step(v.table(),n)
    b=v.branch(n)
    if n:
        for i in range(v.step_width):
            for j in range(v.step_width,n*v.step_width+v.step_width):
                assert a[v.p+v.stop+j][v.p+v.stop+i]==w.moved(v.east()[i],0,v.p),(v,i,j)
    assert bt_step(v.bt(),n)==gr.decode(b)
    z=v.start(n,not n).check(st)
    for _ in range(25):
        if z.a:
            k=0 if len(z.a)>28 else rng.choice((0,0,1,1,2,3))
            z=z.move(k,st,False);st['steps']+=1
            if z.a:z.check(st)
        if b:
            inspect(b,v,n,st);st['tables']+=1
            t=bt_step(gr.decode(b),rng.choice((0,0,1,1,2,3)))
            le=len(tuple(_word(t)))
            if le>1300:b=()
            elif le>160 or le>15 and rng.randrange(15)==0:b=gr.encode(_prefix(t,rng.randint(1,le-1)),check=False)
            else:b=gr.encode(t,check=False)

from low.native_bt import _word,_prefix

def run(N=200,seed=19):
    rng=Random(seed);st=Counter()
    for i in range(N):
        v=sample(rng)
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            assert w.encode(v.y())==v.table()
            assert identify(True,v.bt())==identify(False,v.y())==v
            for n in range(3):check(v,n,rng,st)
        except:
            print('FAIL',v,v.y(),show_bt(v.bt()),flush=True);raise
        st['rows']+=1
    return st

if __name__=='__main__':print(run())
