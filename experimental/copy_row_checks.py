"""逐段核对末数区间、两种反读和原生标准性。"""
from collections import Counter
from .copy_row import Band
from .three import Three,parameters
from .diagonal import Point
from .global_fork import Rooted,Drop
from .global_middle import Shift
from full import grades as gr, weak_y as w, calibrated as ca
from full.embedding import bt_standard


def check(u,c,v,stats,heavy):
    y=u.y(c)
    f=u.form(c)
    assert v.form()==f
    if heavy:
        b=gr.decode(f)
        assert bt_standard(b) and w.standard(y)
        assert w.decode(v.table())==y and v.y()==y
        p=Point(u.levels,u.copies)
        assert ca.locate(False,y,check=False)==ca.locate(True,b,check=False)==(p,False)
        assert ca.translate(False,y,check=False)[0]==b and ca.translate(True,b,check=False)[0]==y
        stats['native']+=1


def run(D=5,R=3,heavy=1):
    result=Counter()
    for d in range(1,D+1):
        for r in range(1,R+1):
            for h in ((),(d+1,d)):
                u=Band(h+(d,),r)
                a=u.a
                assert not heavy or w.standard(u.upper) and not w.standard(u.upper[:-1]+(u.end+1,))
                assert u.bt(u.end)==Point(u.levels,r+1).bt()
                result['band']+=1
                c=u.begin
                prev=None
                for b in range(a+2,u.top+1):
                    i,j,k=parameters(a,b)
                    plus=i>j-1+int(k==j)
                    W=Three(a,b)
                    if b<u.top:
                        raw=Drop.read_table(W.table())
                        assert raw is not None and (raw.case=='plus')==plus
                        t=Rooted(h,r,raw)
                    for e in range(r if plus else 0,-1,-1):
                        assert u.right(b)==c+e and u.slot(c)==(b,e)
                        f=u.form(c)
                        assert prev is None or f>prev
                        prev=f
                        assert u.read_form(f)==c and Band.recognize(f)==(u,c)
                        if b<u.top:check(u,c,Shift(t,r-e) if e else t,result,heavy)
                        result['shift' if e else 'center']+=1
                        c+=1
                assert c==u.end+1
    return result


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))

