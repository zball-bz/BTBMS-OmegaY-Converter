"""P0 同胞的双根、双位混合。只核对实际词的五类义务，不判定原始肯定。"""
from collections import Counter
from full import raw_steps as rw,weak_y as w
try:
    from experimental.bare_ports import one,pair
except ModuleNotFoundError:
    from bare_ports import one,pair


def run_one(d,m,n,units,out):
    v,T,B=pair(d,m)
    stride=m+n
    a=rw.step(rw.step(T,n),units+6)
    # 第 1 至 3 个完整单位的主点是两枚提前号及其上界。
    early=tuple(stride*j for j in (1,2,3))
    p=4*stride
    g=p+m-1
    q=tuple(range(p+1,g))
    mu1,mu2,top=(one(i,d)for i in early)
    Q=one(p,0)
    F=one(p,d)
    H=one(p,d+1)
    assert mu1<mu2<top<Q
    assert rw.Lookup(a).available(g,mu2)
    assert a[-1][g]==Q
    h=len(a)-1
    a=rw.cap(a,g,Q,1)
    offset=h-g
    assert a[h][g]>=top and a[h][p]==H and all(a[h][u]==Q for u in q)
    late=tuple(p+i*stride+offset for i in range(1,units+1))
    b=late[-1]
    # b 是带 H(b) 孩子的终端。真正的封闭准备均在 b 前。
    assert a[b+1][b]==one(b,d+1)
    a=rw.step(a[:b+2],units)
    wake=tuple(range(b,b+units+1))
    assert all(a[z][s]==one(s,d)for i,z in enumerate(wake)for s in wake[:i])
    assert all(a[z][g]>=mu2 and a[z][h]==Q and a[z][p]==F for z in wake)
    b=wake[-1]
    assert all(a[t][g]>=top and a[t][h]==Q and a[t][p]==F for t in late)
    assert all(a[t][s]==one(s,d) for i,t in enumerate(late)for s in late[:i])

    first=rw.cap(a,g,mu2,1)
    z=b+n
    assert first[b][p]==H and first[b][g]<mu2 and first[b][g]>=mu1
    assert all(first[b+i]==first[b]+(Q,)+((),)*(i-1)for i in range(1,n+1))
    assert w.bad_root(first[z])==p
    final=rw.step(first[:z+1],3)
    D=z-p
    sigma=lambda u:u if u<p else u+D
    t=lambda u:u if u<h else b if u==h else sigma(u)
    bundle=early+(p,)+q+(g,h)+late[:-1]
    for f in (sigma,t):
        goal=tuple(f(i)for i in bundle)
        assert all(i<j for i,j in zip(goal,goal[1:]))
        P,G,L=f(p),f(g),f(h)
        U=one(P,0)
        for i in range(1,n+1):
            assert final[G+i]==final[G]+(U,)+((),)*(i-1)
            out['children']+=1
        assert final[G][P]==one(P,d+1) and final[L][P]==one(P,d+1)
        assert final[L][G]>=mu1 and all(final[L][f(q0)]==U for q0 in q)
        for x in late[:-1]:
            X=f(x)
            assert final[X][G]>=mu1
            assert final[X][L]>=U and final[X][P]==one(P,d)
            assert all(final[X][f(i)]>=U for i in q)
            for y in late[:-1]:
                if y<x:
                    assert final[X][f(y)]==one(f(y),d)
                    out['late']+=1
        for witness in wake[1:-1]:
            last=f(witness)
            assert final[last][G]>=mu1 and final[last][L]>=U
            assert final[last][P]>=one(P,d)
            assert all(final[last][f(q0)]>=U for q0 in q)
            assert all(final[last][f(u)]==one(f(u),d) for u in wake[1:-1] if u<witness)
            assert all(final[last][f(u)]==one(f(u),d)for u in late[:-1])
            out['reserves']+=1
        if f is sigma:
            assert final[p+2*D][L]<U
            out['cross']+=1
        # 只选早阶段和严格晚指标。价格根先于 p，故跨空隙后仍逐个重号。
        marks=early+late[:-1]
        for i,x in enumerate(marks):
            for y in marks[:i]:
                for r in early:
                    if r>y:break
                    for u in range(d+1):
                        c=one(r,u);c1=one(f(r),u)
                        assert rw.Lookup(a).available(y,c)==rw.Lookup(final).available(f(y),c1)
                        assert (a[x][y]>=c)==(final[f(x)][f(y)]>=c1)
                        out['low']+=1
                for tt in early:
                    h0=one(tt,d)
                    for k,w0 in enumerate(late[:-1]):
                        if k>=d or w0>y:break
                        h0=w.extend(h0,w0,d-1-k)
                        h1=w.moved(h0,h,D)
                        assert rw.Lookup(a).available(y,h0)==rw.Lookup(final).available(f(y),h1)
                        assert (a[x][y]>=h0)==(final[f(x)][f(y)]>=h1)
                        out['higher']+=1
        out['maps']+=1
    assert final[t(late[0])][g]<mu2<=a[late[0]][g]
    out['lost']+=1
    out['max']=max(out['max'],len(final))


def run(D=3,M=5,N=4,units=9):
    c=Counter()
    for d in range(D+1):
        for m in range(2,M+1):
            for n in range(1,N+1):run_one(d,m,n,units,c)
    return dict(c)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
