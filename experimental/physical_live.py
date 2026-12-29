"""对照原 Y 的局部见证和完整 BT 实表给出的两色。"""
import sys
from collections import Counter
from experimental import grade_gap_colours as colours
from experimental import graded_letters as g
from full import grade_order_y as levels
if __package__:
    from .physical_branch_sets import facts, source
else:
    from physical_branch_sets import facts, source


def audit(d=8,n=100,seed=561,mode=1,lim=10):
    witness=(1,6,7)
    assert facts(witness).C=={4}
    assert colours.colours(g.predict(witness)).N==set()
    totals=Counter()

    def odd(x):
        return 2*x-1 if x else 0

    for y,b in source(d,n,seed,mode,lim):
        if b is None:
            b=g.predict(y, check=False)
        a=facts(y)
        c=colours.colours(b, check=False)
        assert c.A==a.A and c.marks<=a.C,(y,a,c)
        totals["terms"]+=1
        totals["strict"]+=int(a.C-{1}!=c.marks)
        if totals["terms"]<=12:
            u=levels.rename(y,odd,check=False)
            z=facts(u)
            assert z.A==set(map(odd,a.A)) and z.C==set(map(odd,a.C))
            totals["renamed"]+=1
    print(dict(totals))


if __name__=="__main__":
    audit(*map(int,sys.argv[1:]))
