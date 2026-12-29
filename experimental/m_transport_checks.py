"""独立检查同栈上所有允许写入的槽，不只检查某次付款要用的一枚。"""
from collections import Counter
from random import Random
from full import grades as bt
from full.embedding import bt_standard
if __package__:
    from . import m_open as op, m_scale as scale
else:
    import m_open as op, m_scale as scale


def candidates(z,stats):
    y=z.S;f=z.f
    for g,children in y.groups.items():
        p=y.src[g]
        H=z.J(g)
        guard=op.E(f[p],z.d,z.level(g)+1)
        window=op.E(f[p],z.d,z.level(g))
        test=(window[0],window[1]+((((1,0),op.bare),),))
        assert window<test<guard<=H
        for x in range(g+1,len(z.y)):
            if y.path[x][:len(y.path[g])]!=y.path[g] or g in y.path[x]:continue
            X=f[x]
            for i,(b,U) in enumerate(z.col(x)):
                if op.key(X,U)<=H:continue
                stats["taller"]+=1
                c=z.col(x)[:i]+((b,U),)
                stack=z.trace(x)
                r=X
                while r>f[p]:
                    r=next((a for v,a in stack[r] if v>(test,)),-1)
                if r!=f[p]:continue
                stats["sufficient"]+=1
                k=op.unkey(X,H)
                J=k[0],k[1]+(((X,op.bare),),)
                target=z.cut(x,c[:-1]+((b,J),))
                assert bt_standard(bt.decode(target)),(z.y,g,x,i,f,op.disp(z.B)[:1000],op.disp(target)[:1000])
                stats["by-position:"+str(i)]+=1
                if len(y.path[x])>len(y.path[g]):stats["deep"]+=1


def sample(d=1,N=5,seed=912):
    rng=Random(seed+d)
    stats=Counter()
    for i in range(N):
        if i%2:z=scale.cover(d,1)
        else:
            n=rng.choice((1,2))
            z,_=op.hand(d,n,1,2,False)
        for _ in range(15):
            if not z.y or len(z.y)>30:break
            candidates(z,stats)
            n=rng.choice([0,0,0,1,1,2])if len(z.y)<20 else 0
            z,kind=z.move(n)
            stats["states"]+=1
    return stats


if __name__=="__main__":
    import sys
    print(sample(*map(int,sys.argv[1:])))
