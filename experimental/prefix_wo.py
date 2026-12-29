"""检验前缀载入、正嵌入下降和对内部单址的访问。"""
from collections import Counter
from random import Random
from full import weak_y as w
from .chain_fair import _shift
from .ridge_port import _clip


def moved(y,c,h,n):
    t,p=w._unpack(y,False)
    u=len(y)-1
    v=w._save(p,_clip(t,p,c,u,h,u),check=True)
    assert v<=y[-1]
    z=y[:-1]+(v,)
    assert w.cut(z,check=False)[2]==c
    return w.step(z,n,check=False)


def present(T,y,r,q,c,u,score):
    a=w.encode(T,check=False)
    b=w.encode(y,check=False)
    assert q<c<=u<r[0]and r[-1]<len(y)
    assert b[u][q]and (u==c or b[u][c])
    for j,d in enumerate(r):
        assert b[d][q]and b[d][c]
        for i,e in enumerate(r[:j]):
            assert e<d and _shift(a[j][i],r)<=b[d][e]
            score["arcs"]+=1
            score["long"]+=len(a[j][i])>2
    score["max"]=max(score["max"],len(y))


def run(T,rng,score,depth):
    d=len(T)
    src=w.encode(T,check=False)
    degree=max([1]+[h[0][2]for a in src for h in a if h])
    r=tuple(2*i+1 for i in range(d))
    q,c,u,x=(2*d+i for i in range(4))
    p=tuple(w.extend((),j,degree)for j in range(x))
    y=w.decode(tuple(p[:i]for i in range(x+1)))
    y=moved(y,0,w.extend((),0,1),1)
    r=tuple(v+x for v in r)
    y=y[:r[-1]+1]
    present(T,y,r,q,c,u,score)
    head=w.extend((),0,0)
    for _ in range(depth):
        if len(T)<2:break
        x=len(y)-1
        b,j,g=w.cut(T,check=False)
        n=rng.randrange(3)
        U=w.step(T,n,check=False)
        if n and g>=0:
            a=r[g]
            h=_shift(b[-1][g],r)
            y=moved(y,a,h,n+1)[:x+n*(x-a)+1]
            r=r[:-1]+tuple(t+k*(x-a)for k in range(1,n+1)for t in r[g:-1])
            score["copies"]+=1
        else:
            r=r[:-1]
            score["truncs"]+=1
        assert r[-1]<len(y)-1
        present(U,y,r,q,c,u,score)
        width=len(y)-1-q
        y=moved(y,q,head,1)[:r[-1]+width+1]
        q,c,u=q+width,c+width,u+width
        r=tuple(t+width for t in r)
        present(U,y,r,q,c,u,score)
        assert r[-1]==len(y)-1
        T=U
        score["visits"]+=1
        if len(y)>160:break
    score["cases"]+=1


def test(count=180,seed=29133,depth=3):
    rng=Random(seed)
    s=Counter()
    for i in range(count):
        while True:
            T=(1,)+tuple(rng.randrange(1,9)for _ in range(2+i%4))
            if all(h[0][2]<=1 for a in w.encode(T,check=False)for h in a if h):break
        run(T,rng,s,depth)
    print(dict(s))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
