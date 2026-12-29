"""任意正首直接根块转向和相对参数的双向复算。"""
from random import Random
from collections import Counter
from .direct_switch import *
from .direct_bound_checks import level
from .direct_checks import probes
from .direct_power_checks import PARAM
from .direct_power_cover import exponents


def switches(rng,size,d,m):
    seen=set()
    def extra():
        for z in level(d,m):
            yield from z
        for y in probes(rng,size,d):
            z=read(y)
            yield z
            if z.rows and z.rows[-1][0][0]:
                h=z.rows
                W=h[-1][0]
                if len(W)>1:
                    i=rng.randint(1,len(W)-1)
                    yield Direct(h+((W[:i],h),))
    for z in extra():
        if not z.rows or not z.rows[-1][0][0]or z in seen:continue
        seen.add(z)
        yield Switch(z)


def test(n=1500,d=2,steps=3,seed=792,m=5):
    from low.native_bt import show_bt
    rng=Random(seed);st=Counter()
    for v in switches(rng,n,d,m):
        raw=v.tree.bt()+(((v.x,()),(0,())),)
        if not v.strict:
            assert not bt_standard(raw)
            st["blocked"]+=1
            continue
        b=v.bt()
        assert bt_standard(b),(v,show_bt(b))
        y=v.y(raw=True)
        z=folded(v)
        assert strong.standard(z),(v,y,z)
        st['folds']+=int(z!=y)
        assert crown(z)==explicit(v)==normalize(y),(v,y,z,explicit(v))
        assert translate(explicit(v))==b and translate(b,True)==explicit(v)
        st['cases']+=1
        st['live']+=int(bool(v.tree.rows[-1][1]))
        st['long']+=int(v.x<len(b)-2)
        for k in range(steps):
            a=bt_step(b,k)
            u=wy.step(y,k,check=False)
            assert bt_step(b,k+1)==v.bp((a,))
            assert wy.step(y,k+1,check=False)==v.yp(u),(v,y,k)
            st['children']+=1
    print(dict(st),flush=True)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
