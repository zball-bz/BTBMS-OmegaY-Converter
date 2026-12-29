"""按实际地址与原支独立核对各段整数偏移、全局截口和程序逆读。"""
from full.plateau_head import Head,Spread,line, Plateau,gr
from full import weak_y as w
from experimental.fork_prefix import at_y
from full.embedding import bt_standard
from full.calibrated import locate,compare
from convert import _derive
from experimental.graded_trees import Outside
from collections import Counter
from random import Random
from low.native_bt import bt_step
def samples(v,r,n):
    D=v[-1]
    p=len(v)-1
    seq=line((D,),r)
    for g in range(r+1):
        if g:
            for j in range(p):yield Head.edge(v,r,g,j)
        for c in range(seq[g]+1,seq[g+1]+1):
            if n and seq[g+1]-seq[g]>n and c>seq[g]+3 and c<seq[g+1]-3:continue
            yield Head.lift(v[:-1],Plateau(D,r,c))
def test(n=1):
 st=Counter()
 for r in range(1,5):
    for v in [(1,1),(2,1),(2,2),(2,2,1),(3,2,2),(4,3,3,3),(3,3),(7,6,4,2)]:
        last=()
        for z in samples(v,r,0 if (r<3 and v[-1]<3 and len(v)<4)else 9):
            try:
                b=z.bt()
                y=z.y()
                assert bt_standard(b) and w.standard(y),(b,y)
                assert Head.read(v,r,True,b)==Head.read(v,r,False,y)==z
                col=w.encode(y)[-1]
                if z.j==z.p:assert w.encode(y)==at_y(w.encode(z.local.y()),v[:-1])
                else:
                    h=w.extend((),z.j,0)
                    assert col==tuple(w.extend((),i,v[i])for i in range(z.j))+(h,)*(z.p+z.g+1-z.j)+((),)*z.tail
                assert locate(True,b)==locate(False,y)
                assert not last or last[0]<b and last[1]<y
                last=b,y
                if z.g and z.tip:
                    assert w.bad_root(col)==z.g+z.p
                    for m in (2,3):
                        x=w.step(y,m-1)
                        u=bt_step(b,m-1)
                        if z.j==0:
                            h=Spread(v,r,z.g,m)
                            assert h.y()==x and h.bt()==u and Spread.read(v,r,False,x)==Spread.read(v,r,True,u)==h
                            st['run']+=1
                            assert _derive(False,x)[0]==u and _derive(True,u)[0]==x
                st["heads"]+=1
                if n:
                    assert not compare(y,b)
                    for side,q,u0 in ((True,b,y),(False,y,b)):
                        try:t,k=_derive(side,q)
                        except Outside:raise
                        else:
                            assert t==u0,(t,u0,k)
                            st['routed']+=1
            except:
                print('bad',z,z.j,z.g,z.y(),gr.format_compact(z.form()),flush=True)
                raise
        print(r,v,st,flush=True)
if __name__=='__main__':test()
