"""带共同前缀的早付款及局部末列，核对真实后裔。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .plateau_head_cover import draw
from .plateau_checks import inspect
from .plateau_fixed import inspect as marked
from full.plateau_head import Spread
from full import grades as gr
from low.native_bt import bt_step,_prefix,_word

def test(N=400,seed=7102,L=22):
    rng=Random(seed)
    st=Counter()
    for i,z in enumerate(draw(rng,N)):
        if z.tip and not z.j:
            z=Spread(z.levels,z.r,z.g,rng.randint(2,4))
        check=marked if isinstance(z,Spread) or not z.g and not z.tip else inspect
        st['terms']+=1
        for n in range(1,4):
            f=z.bt()
            path=[n]
            b=bt_step(f,n)
            assert gr.encode(b)==gr.step(z.form(),n)
            for j in range(L):
                if not b:break
                t=gr.encode(b,check=False)
                try:check(z,n,t,st)
                except:
                    print('bad',z,path,gr.format_compact(t)[:400],flush=True);raise
                st['tables']+=1
                k=rng.choice((0,0,1,1,2,3))
                b=bt_step(b,k)
                path.append(k)
                size=len(tuple(_word(b)))
                if size>470 or size>23 and rng.randrange(9)==0:
                    b=_prefix(b,rng.randint(12,min(size,165)))
    print(st)
if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

