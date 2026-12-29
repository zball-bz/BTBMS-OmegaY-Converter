"""物理签发表上界与两种提前插入。"""
from random import Random
from collections import Counter
from full import raw_steps as raw
from low.native_bt import bt_step,_word,_prefix
try:
    from experimental.crest_fork_checks import physical
    from experimental.crest_levels import points,one,two,gr,w
except ModuleNotFoundError:
    from crest_fork_checks import physical
    from crest_levels import points,one,two,gr,w


def run(D=2,L=2,M=1,N=3,cycles=12,seed=623):
    rng=Random(seed)
    out=Counter()
    for v in points(D,L,M,N):
        out['points']+=1
        for n in range(4):
            b=v.code(n)
            for _ in range(cycles):
                if not b:break
                physical(v,n,b,out)
                out['tables']+=1
                u=bt_step(gr.decode(b),rng.choice((0,0,1,1,2,3)))
                size=len(tuple(_word(u)))
                if size>1100:break
                if size>140 or size>8 and rng.random()<.09:
                    u=_prefix(u,rng.randint(1,size-1))
                b=gr.encode(u,check=False)
    return dict(out)


def transport(D=2,L=2,M=0,N=3):
    out=Counter()
    for v in points(D,L,M,N):
        p=v.width+1
        n=7+v.d
        src=raw.step(v.table(),n)[:n*p+1]
        r=tuple(range(2*p,n*p+1,p))
        q=p+len(v.top)
        k=v.top[-1]
        Q=two(p,v.d,q,k)
        assert src[-1][q]==Q
        # 把旧 q 的整条正维延长放到新 q 以前。
        A=[]
        for i,u in enumerate(r[:k]):
            J=w.extend(Q if i==0 else A[-1][1],u,k-1-i)
            assert raw.Lookup(src).available(u,J)
            A.append((u,J))
        mid,r1,move=raw.insert(src,r,q,Q)
        qq=move(q)
        assert r[k-1]<qq
        assert all(mid[qq][u]>=h for u,h in A)
        out['inside']+=1
        for j,degr in enumerate(v.degrees,1):
            if degr==k:continue
            a=move(q+j)
            rprice=two(p,v.d,qq,degr)
            assert mid[-1][a]==rprice<mid[a][qq]==mid[-1][qq]
            assert all(h<rprice and mid[a][u]>=h for u,h in A)
            later=[]
            for i,u in enumerate(r1[:degr]):
                J=w.extend(rprice if i==0 else later[-1][1],u,degr-i-1)
                assert raw.Lookup(mid).available(u,J)
                later.append((u,J))
            b,r2,s=raw.insert(mid,r1,a,rprice)
            c,r3,f=raw.insert(b,r2,p,one(p,v.d+1),s(a))
            for z in (f(p),)+r3:
                assert c[z][qq]==two(p,v.d,qq,k)and c[z][p]>=one(p,v.d)
                assert all(c[z][u]>=h for u,h in A+later)
                out['first']+=len(A)
                out['later']+=len(later)
            out['moves']+=1
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
    print(transport())
