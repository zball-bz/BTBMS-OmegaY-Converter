"""独立核对同列实地址、边界计数、接缝价格与各份的搬运。"""
import sys
from experimental.three import Three, script
from experimental.m_open import named
from collections import Counter
from random import Random
from full import weak_y as w, grades as gr

def h(p,d):
    return w.extend((),p,d)


def mark(p,t,j,k):
    return w.extend(h(p,j),t,k)


def poly(addr,limit):
    if len(addr)==2 and w.degree(addr)==limit:
        return ((limit,()),)
    pairs=w.pairs(addr)
    out=[]
    for t in reversed(range(limit)):
        u=next((q for q,e in pairs if e<=t),None)
        out.append((t+1,()) if u is None else named(u,t))
    return tuple(out)


def price(addr,s,tab):
    _,turn,d,j,k,r=s
    p,u=addr[0][1:]
    v=(named(p,d),)
    if not u:return v
    if u==d+1:
        assert len(addr)==2
        return v+((d,()),gr.BARE)
    if len(addr)>2 and u==j and turn!='single':
        g,b=addr[1][1:]
        if tab[g][p]==h(p,d+1):
            assert turn!='alias'
            top=k-int(turn=='rep')
            assert b<=top
            n=sum(tab[t][p]==h(p,d+1) and tab[g][t]==mark(p,t,j,top)
                  for t in range(p+1,g))
            assert turn=='rep' or n==0
            return v+(((j-1,()),)if j>1 else ())+((top,()),)*n+poly(addr[1:],top)
    return v+poly(addr,min(q for q in (j-1,j,d,r) if q>=u))


def verify(a,s,y,stats):
    _,turn,d,j,k,lim=s
    top=k-1 if turn=='rep' else k
    for x,c in enumerate(a):
        stats['columns']+=1
        for g in range(x):
            for p,v in enumerate(a[g]):
                if v!=h(p,d+1):continue
                high=(a[x][p]==v)
                if turn=='single':
                    assert c[g]<=h(p,j)
                    continue
                if turn=='alias':
                    assert c[g]<=h(p,j-1)
                    continue
                assert c[g]<=mark(p,g,j,top),(s[1:],y,g,x,c[g])
                if high and turn=='paired':
                    assert c[g]<mark(p,g,j,top),(s[1:],y,g,x,c[g])
                for t in range(p+1,g):
                    if a[g][t]>=mark(p,t,j,0):
                        assert a[t][p]==v,(s[1:],y,p,t,g)
                    if c[g]>=mark(p,g,j,0):
                        assert c[t]<h(p,j)
                        if a[t][p]==v:
                            assert c[t]==a[g][t],(y,p,t,g,x,c[t],a[g][t])
    rows=w.rows(y,check=False)
    V=[]
    for x,row in enumerate(rows):
        look={b:price(b,s,a)for b,_ in row}
        vs=tuple(look.values())
        if not all(u<v for u,v in zip(vs,vs[1:])):
            for u,v in zip(list(look),list(look)[1:]):
                if look[u]>=look[v]:
                    print('err',y,s[1:],x,w.pairs(u),w.pairs(v),look[u],look[v])
                    raise AssertionError
        stats['fees']+=len(vs)
        V.append(look)
    return V


def compare(y,n,s,out):
    a=w.encode(y,check=False)
    A=verify(a,s,y,out)
    nxt=w.step(y,n,check=False)
    if not n or len(nxt)<len(y):return nxt
    b=w.encode(nxt,check=False)
    x=len(y)-1
    root=w.bad_root(a[-1])
    B=verify(b,s,nxt,out)
    width=x-root
    for r in range(root,x):
        q=b[x][r]
        if q:
            assert A[x][q]==B[x][q]<A[x][a[x][root]]
            out['seam']+=1
    for j0 in range(n):
        dist=(j0+1)*width
        move=lambda t:t+dist if t>=root else t
        for t in range(root,x):
            if t>root:
                for m in range(root,move(root)):
                    q=b[move(t)][m]
                    if q:
                        assert B[move(t)][q]==B[move(root)][q]
                        assert B[move(t)][q]<=B[move(t)][b[move(t)][move(root)]]
                        assert B[move(root)][q]<=B[move(root)][b[move(root)][m]]
                        out['gap']+=1
            for old,val in A[t].items():
                new=w.moved(old,root,dist)
                assert new in B[move(t)]
                v=tuple((k,gr._move(f,lambda u:(0,move(u[1])) if u[0]==0 else u))for k,f in val)
                assert B[move(t)][new]==v,(y,s[1:],root,t,n,dist,old,new,val,v,B[move(t)][new])
                out['images']+=1
    return nxt


def trials(d=2,budget=40):
    rng=Random(68237)
    a=d+3
    out=Counter()
    for b in range(2*a+1,Three(a,1).top-2*d-1):
        s=script(Three(a,b))
        out["seeds"]+=1
        for rep in range(budget):
            y0=1,a,b
            y=w.step(y0,rng.randint(1,4),check=False)
            for i in range(28):
                if len(y)<=2:break
                n=0 if len(y)>14 else rng.choice((0,0,0,1,1,2))
                out['steps']+=1
                y=compare(y,n,s,out)
    return dict(out)


if __name__=='__main__':
    print(trials(*map(int,sys.argv[1:])))
