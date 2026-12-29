from full.closed_fees import build,build_y,floor,root
from full import ordinal_y as oy, weak_y as wy
from full.normal_y import normalize
from low.native_bt import bt_step
from random import Random
from collections import Counter
def test(n):
 a=Counter()
 g=Random(3288)
 for d in [1,2,3,4,6]:
    for bt in (False,True):
        f=bt_step if bt else wy.step
        start=root(bt,d)
        lo=build(bt,d,())
        for j in range(n):
            z=start
            for i in range(g.randrange(1,11)):
                if len(z)>15 or (not bt and max(z)>10**6):break
                z=f(z,g.randint(0,2 if bt else 3))
                if z<lo:break
                try:
                    s,hit=floor(bt,d,z,validate=True)
                    if s and not bt:
                        assert build_y(d,s)==normalize((1,2,d+5)+tuple(v+d+7 for v in oy.thin(s)))
                    a[bt,hit]+=1
                except Exception as e:
                    print('FAIL',d,bt,z,flush=True)
                    raise
        print(d,bt,a,flush=True)
if __name__=='__main__':
 import sys
 test(int(sys.argv[1]))
