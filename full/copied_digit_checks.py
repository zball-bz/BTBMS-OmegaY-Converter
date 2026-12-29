"""逐个核对复制区间中的单个数字，用此前各分支分别复算。"""
from __future__ import annotations

from collections import Counter
from random import Random
from .copied_digit import DigitRow,local
from . import weak_y as w,grades as gr
from .embedding import bt_standard
from experimental import cooled,early_global, fork_prefix
from experimental.three import Three
from experimental.copy_row import Band


def sweep(D,r,head=(),route=True):
    from convert import _derive
    z=DigitRow(head+(D,),r)
    part=Band(z.levels,r) if r else None
    counts=Counter()
    old=()
    if r:assert not w.standard(z.upper[:-1]+(z.end+1,))
    for c in range(z.begin,z.end+1):
        y=z.y(c)
        col=z.column(c)
        f=z.write(col)
        assert f>old
        old=f
        assert w.encode(y)==fork_prefix.at_y(local(D,r)+(col,),head)
        b=gr.decode(f)
        assert bt_standard(b) and gr.encode(b,check=False)==f
        assert DigitRow.recognize(f)==DigitRow.read_y(y)==(z,c)
        if part is None:
            expect=fork_prefix.at_bt(Three(D+2,c-z.offset).form(),head)
            counts['three']+=1
        elif c>=part.begin:
            expect=part.form(c)
            counts['band']+=1
        else:
            try:u=cooled.identify(False,y)
            except ValueError:u=early_global.identify(False,y)
            expect=u.form()
            counts[type(u).__name__]+=1
        assert expect==f
        if route:
            assert _derive(False,y)[0]==b and _derive(True,b)[0]==y
        counts['pairs']+=1
    return counts


def wide():
    stat=Counter()
    rng=Random(5317)
    def sample(v,r,k):
        z=DigitRow(v,r)
        for c in [z.begin,z.begin+1,z.end-1,z.end]+[rng.randint(z.begin,z.end)for _ in range(k)]:
            f=z.form(c)
            assert DigitRow.recognize(f)==DigitRow.read_y(z.y(c))==(z,c)
            stat['trials']+=1
        stat['rows']+=1
    sample((10**5,),1,12)
    sample((10**27,),2,30)
    sample((10**80,),1,20)
    sample((10**14+2,10**14+1,10**14),2,16)
    for _ in range(32):
        v=tuple(sorted([rng.randint(1,24)for _ in range(rng.randint(1,3))],reverse=True))
        sample(v,rng.randint(0,5),24)
    return stat

if __name__=='__main__':
    import sys
    if len(sys.argv)==1:print(wide())
    else:
        d,r,*h=map(int,sys.argv[1:])
        print(sweep(d,r,tuple(h)))

