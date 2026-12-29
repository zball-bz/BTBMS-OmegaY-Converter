"""在每一枚实际主位以前放旧号，随后从每一真列恢复。"""
if __package__:
    from .indexed_tip import *
    from .sinking_ports import Fixed
else:
    from indexed_tip import *
    from sinking_ports import Fixed
from low.native_bt import _word,_prefix,bt_step


def shifted(h,idx):
    return tuple((0,idx[p],d)for p,d in w.pairs(h))+(w.END,)if h else ()


def port(v,st):
    b=v.b
    A=raw.step(v.table(),b+2)
    idx=list(range(b+2));earlier={}
    # 逐个真实插入，各次保留整词后的像。每次消耗一枚休眠末叶。
    for i in range(b):
        t=idx[i];n=len(A)-1
        H=shifted(v.addr[i],idx)
        assert A[idx[i+1]][t]==H and A[n][idx[i+1]]
        Q=raw.Lookup(A).floor(t,H,True)
        A=raw.cap(A,t,H,1,via=idx[i+1])
        earlier[i]=(t,Q)
        idx=[r+n-t if r>=t else r for r in idx]
        assert A[idx[i]][t]==Q
        assert A[idx[i+1]][idx[i]]==shifted(v.addr[i],idx)
        st['prep']+=1
    end=idx[-1];A=A[:end+1]
    for i in reversed(range(b+1)):
        t=idx[i]
        H=shifted(v.addr[i],idx)
        assert A[end][t]==H
        prefix0=()
        for u,j in w.pairs(v.addr[i]):
            z=idx[u]
            if prefix0:
                K0=shifted(prefix0,idx)
                assert A[z][w.root(K0)]>=K0
                if u<i:
                    assert A[t][z]>=plus(K0,z,0)
                    a,q=earlier[u]
                    if prefix(v.addr[u])==prefix0 and w.root(v.addr[u])==u:
                        assert a<z and A[t][a]>=q
                        st['self_ledger']+=1
                    for r in range(w.root(K0)+1,z):
                        if A[z][r] and A[z][r]<plus(K0,z,0):
                            assert A[t][r]>=A[z][r]
                            st['low_history']+=1
            prefix0=plus(prefix0,u,j)
        Q=raw.Lookup(A).floor(t,H,True)
        if i<b and w.root(v.addr[i])==i:
            assert Q==plus(prefix(H),t,w.degree(H)-1)
        elif i<b:assert Q==plus(H,t,w.degree(H)-1)
        else:assert Q
        d=end-t
        old=A;A=raw.cap(A,t,H,3)
        for k in (1,2,3):
            x=t+k*d
            assert A[x][:t]==old[t]
            for j in range(k):
                assert A[x][t+j*d]==w.moved(Q,t,j*d)
            if i:
                assert A[x][idx[i-1]]==shifted(v.addr[i-1],idx)
            for j in range(t+1,end):
                if old[end][j] and old[end][j]<H:
                    assert A[x][j]>=old[end][j]
                    st['support']+=1
            st['seams']+=1
        end=t+2*d;A=A[:end+1]
    st['words']+=1


def run(D=3,N=5,rounds=4,seed=623):
    st=Counter();rng=Random(seed)
    for v in series(D,N):
        try:
            port(v,st)
            m=Fixed(v,rng.randint(1,3));b=gr.decode(m.orig)
            for j in range(rounds):
                if not b:break
                m.profile(gr.encode(b,check=False),st)
                st['tables']+=1
                b=bt_step(b,rng.choice((0,0,1,1,2)))
                n=len(tuple(_word(b)))
                if n>500:break
                if n>140 or (n>8 and rng.randrange(7)==0):b=_prefix(b,rng.randrange(1,n))
        except Exception: print(v,flush=True);raise
    return dict(st)

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
