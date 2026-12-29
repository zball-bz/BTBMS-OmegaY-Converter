"""复合下降费用的真实首块激活、逐层恢复和末键检验。"""
from low.native_bt import _prefix,_word,bt_step
if __package__:
    from .slice_tip import *
    from .sinking_ports import Fixed
else:
    from slice_tip import *
    from sinking_ports import Fixed


def ports(v,st):
    A=raw.step(v.table(),2)
    off=len(A)-1
    A=raw.cap(A,0,v.addr[0],1,via=1)
    last=off+v.b+1
    A=A[:last+1]
    for i in reversed(range(v.b+1)):
        t=off+i
        hi=w.moved(v.addr[i],0,off)
        assert A[last][t]==hi
        # 所有较早实字的根都在这里能用。
        prefix=()
        for _,x,d in hi[:-1]:
            if prefix:
                y=w.root(prefix)
                assert A[x][y]>=prefix
                assert A[t][x]>=plus(prefix,x,0)
                for k in range(y+1,x):
                    if A[x][k] and A[x][k]<plus(prefix,x,0):
                        assert A[t][k]>=A[x][k]
                    st['early']+=1
            prefix=plus(prefix,x,d)
        old=A
        Q=raw.Lookup(old).floor(t,hi,True)
        if i==0:assert Q==plus((),t,v.D-1)
        elif i<v.b:assert Q==plus(hi,t,w.degree(hi)-1)
        else:assert Q
        A=raw.cap(old,t,hi,3)
        width=last-t
        for r in range(1,4):
            z=t+r*width
            assert A[z][:t]==old[t]
            for k in range(r):
                assert A[z][t+k*width]==w.moved(Q,t,k*width)
            if i:
                h0=w.moved(v.addr[i-1],0,off)
                assert A[z][t-1]==h0
            for j in range(t+1,last):
                if old[last][j] and old[last][j]<hi:
                    assert A[z][j]>=old[last][j]
                    st['low']+=1
            st['seams']+=1
        st['stages']+=1
        last=t+2*width
        A=A[:last+1]


def run(d=4,N=5,rounds=5,seed=711):
    rng=Random(seed);st=Counter()
    for v in series(d,N):
        try:
            ports(v,st)
            for n in (1,2):
                z=Fixed(v,n)
                b=gr.decode(z.orig)
                for _ in range(rounds):
                    if not b:break
                    z.profile(gr.encode(b,check=False),st)
                    st['tables']+=1
                    b=bt_step(b,rng.choice((0,0,1,1,2)))
                    length=len(tuple(_word(b)))
                    if length>920:break
                    if length>105 or length>8 and not rng.randrange(10):
                        b=_prefix(b,rng.randrange(1,length))
            st['words']+=1
        except Exception:print(str(v),v.at(),flush=True);raise
    return dict(st)
if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
