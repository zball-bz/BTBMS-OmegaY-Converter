"""直接在收起双宿主列的次数表上下降，与原生 BTBMS 真支比较。"""
from __future__ import annotations
import argparse,sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from random import Random
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from full import grades as g
from full.embedding import LIMIT
from full.fan import size
from low.native_bt import bt_step,_prefix,show_bt

def check_bounds(c,m,k):
    for q in c:
        tail=None
        for i,(p,(d,body)) in enumerate(q):
            if d>m or d==m and body:raise AssertionError("高度越过初始纯次数")
            if tail is not None and (i>tail or d or body):raise AssertionError("最高次数之后出现了过高的尾价")
            if d==m:tail=i+k
            check_bounds(body,m,k)

def trial(seed):
    r=Random(seed)
    c=Counter()
    for case in range(65):
        m=r.randint(1,7)
        k=0 if case%2==0 else r.randint(1,5)
        v=bt_step(LIMIT,m-1)
        b=((),v[1]+((0,()),)*k)
        for _ in range(30):
            if not b:break
            z=g.encode(b,check=False)
            try:
                assert g.decode(z)==b
                n=r.choice([0,1,1,2,2,3,4,6])
                check_bounds(z,m,k)
                a=g.layer(b,check=False)
                assert b<=bt_step(LIMIT,a) and (a==0 or b>bt_step(LIMIT,a-1))
                info=g.profile(z)
                c['max_depth']=max(c['max_depth'],info.depth)
                c['removed']+=info.removed
                c['late']+=info.late
                c['seen']+=1
                t=g.step(z,n)
                x=bt_step(b,n)
                assert g.decode(t)==x and g.encode(x,check=False)==t
            except Exception as e:
                raise AssertionError((seed,case,m,k,n,show_bt(b))) from e
            b=x
            length=size(x)
            if length>100 or r.random()<.13:
                b=_prefix(x,r.randint(min(length,5),min(length,100)))
    return c

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--seeds',type=int,default=4)
    opt=p.parse_args()
    from full.embedding import bt_standard
    for m in range(1,8):
        v=bt_step(LIMIT,m-1)
        for k in range(6):
            assert bt_standard(((),v[1]+((0,()),)*k))
    with ProcessPoolExecutor(max_workers=opt.jobs) as pool:
        c=Counter()
        for i,b in enumerate(pool.map(trial,range(17321,17321+opt.seeds))):
            c['max_depth']=max(c['max_depth'],b.pop('max_depth',0))
            c+=b
            if i%20==19:print(i+1,c,flush=True)
    print(c)
if __name__=='__main__':main()
