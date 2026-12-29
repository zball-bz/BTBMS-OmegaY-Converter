"""不增前缀的完整末数行。直接枚举标准性、反读及全局次序。"""
from collections import Counter
from itertools import combinations_with_replacement
from full import weak_y as wy,grades as gr
from full.embedding import bt_standard
from .descending_row import Line,bound


def test(m1=1,m2=3,a=9,existing=1):
    from convert import _derive
    stat=Counter()
    store={}
    for m in range(m1,m2+1):
        for v in combinations_with_replacement(range(a,0,-1),m):
            top=bound(v)
            assert not wy.standard((1,)+v+(top+1,))
            stat['rows']+=1
            for c in range(1,top+1):
                t=Line(v,c)
                f=t.form()
                b,y=t.bt(),t.y()
                assert wy.standard(y) and bt_standard(b)
                assert t==Line.from_form(f) and gr.encode(b,check=False)==f
                if existing:
                    assert _derive(False,y)[0]==b and _derive(True,b)[0]==y
                    stat['routed']+=1
                store[y]=f
                stat['terms']+=1
    assert [store[y] for y in sorted(store)]==sorted(set(store.values()))
    return stat


if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))

