"""检查三位词中两种根价与跨到较早父时的末键界。"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from random import Random
from full import grades as gr, weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, _word, _prefix
from experimental import m_open as op
from experimental.fork_band import G,V,bare
from experimental.low_fork_lower import insert


def addr(p,d):
    return w.extend((),p,d)


def val(d,h,p):
    return (op.named(p,d),) + (((h,()),) if h else ())


@dataclass(frozen=True)
class Band:
    d: int
    j: int
    k: int | None
    i: int

    @property
    def h(self):
        return self.j - int(self.k is not None)

    @property
    def r(self):
        return self.i-1

    def edge(self,p,g):
        base = addr(p,self.j)
        return base if self.k is None else w.extend(base,g,self.k)

    def fee(self,p):
        return val(self.d,self.h,p) + (() if self.k is None else ((self.k,()),))

    def two(self,p):
        x = p+2
        body = tuple((p+1,h) for _,h in V(self.d,self.h,x,p))
        if self.k is not None:
            body += ((p+1,(self.k,())),)
        if self.r>self.h:
            body += ((p,(self.r,())),)
        return G(self.d,p),body

    def columns(self,n):
        return tuple(c for a in range(n) for c in self.two(2*a)) + (G(self.d,2*n),)

    def bt(self):
        g,y = self.two(0)
        return gr.decode(((),g,y+((0,bare),)))

    def y(self):
        return w.decode(((),(addr(0,self.d+1),),(addr(0,self.i),self.edge(0,1))))


def bands(D):
    for d in range(1,D+1):
        for j in range(1,d+1):
            for k in (None,*range(j)):
                for i in range(j+int(k is None),d+2):
                    yield Band(d,j,k,i)


def physical(v, f, limit, stat, stack=()):
    start=len(stack)
    stack=list(stack)
    d=v.d
    for pos,c in enumerate(f):
        x=start+pos
        end=next((k for k in range(pos+1,len(f)) if not f[k] or f[k][0][0]<x),len(f))
        body=f[pos+1:end]
        length=0
        while body[2*length:2*length+2]==v.two(x+2*length):
            length+=1
        assert length<=limit
        assert body <= gr._move(v.columns(limit),lambda p:p+x)
        key=gr._move(body,lambda p:(0,p)if p<x else(1,p-x))
        stack.append([None,length,key])
        stat['positions'] += 1
        U=()
        for a,(p,h) in enumerate(c):
            U=op.add(U,gr.key(h,x))
            assert U<=val(d,d,p)+(bare,)
            stat['slots'] += 1
            if start:
                stat['inner']+=1
            q=stack[p][0]
            if q is not None:
                assert U<=v.fee(q)
                if U==v.fee(q):
                    stat['touch']+=1
                    if c[0][0]!=p:
                        stat['switched']+=1
                    charge=U
                    for s,a1 in c[a+1:]:
                        assert s==q
                        charge=op.add(charge,gr.key(a1,x))
                    top=max(U,val(d,v.r,q))
                    assert charge<=top
                    if charge==top:
                        assert length<stack[q][1],(v,f,q,p,x,length)
                        stat['decrease']+=1
                    else:
                        stat['incomplete']+=1
            if U==val(d,d,p)+(bare,):
                assert a+1==len(c)
                stack[-1][0]=p
                stat['full']+=1
            if (op.named(p,d),)<=U<=val(d,d,p) and a+1==len(c):
                assert key<stack[p][2]
                stat['early']+=1
            if h[1]:
                physical(v,h[1],limit,stat,stack)


def history(D=3, count=5, seed=253):
    rng=Random(seed)
    stat=Counter()
    for v in bands(D):
        assert w.standard(v.y()) and bt_standard(v.bt()),v
        stat['points']+=1
        for n in range(5):
            y=w.step(v.y(),n)
            table=w.encode(y)
            assert len(y)==2*n+2
            root=bt_step(v.bt(),n)
            assert root==gr.decode(((),)+v.columns(n))
            for p in range(0,2*n+2,2):
                assert table[p+1][p]==addr(p,v.d+1)
                for s in range(p+2,len(y)):
                    assert table[s][p]==addr(p,v.r)
                    assert table[s][p+1]==v.edge(p,p+1)
            for _ in range(count):
                b=root
                for step in range(40):
                    if not b: break
                    physical(v,gr.encode(b,check=False),n,stat)
                    stat['terms']+=1
                    b=bt_step(b,rng.choice([0,0,1,1,2,3]))
                    size=len(tuple(_word(b)))
                    if size>900:break
                    if size>120 or size>6 and rng.random()<.11:
                        b=_prefix(b,rng.randint(1,size-1))
    return dict(stat)


def transport(D=2):
    stat=Counter()
    for v in bands(D):
        d=v.d
        for p in [2,4]:
            y=w.step(v.y(),p//2+5+d)[:-1]
            right=tuple(range(p+2,len(y),2))
            g=p+1
            h=v.edge(p,g)
            z=addr(p,v.r)
            base=addr(p,v.h)
            b=right[0]
            t=w.encode(y,check=False)
            assert all(t[i][p]==z and t[i][g]==h for i in right)
            evidence=[]
            if v.h:
                # 第一段的严格低价。
                f=base
                for k in reversed(range(v.h)):
                    b=right[v.h-1-k]
                    f=w.extend(f,b,k)
                    evidence.append((b,f))
            if v.k is not None:
                assert h>base
                if v.k:
                    f=h
                    for k in reversed(range(v.k)):
                        b=right[v.k-1-k]
                        f=w.extend(f,b,k)
                        evidence.append((b,f))
                    stat['second']+=1
                else:
                    evidence.append((right[0],base))
                    stat['isolated']+=1
            a,rs,f=insert(y,right,g,h)
            b,rt,u=insert(a,rs,p,addr(p,d+1),f(g))
            r=u(f(p))
            s=u(f(g))
            tab,profiles=w.packed(b)
            assert tab[r][p]==addr(p,d)
            assert tab[g][p]==addr(p,d+1)
            assert tab[r][g]
            assert tab[s][r]==addr(r,d+1)
            if v.k is not None:
                assert tab[r][g]>=base
            for pt in rt:
                assert tab[pt][p]>=addr(p,d)
                assert tab[pt][g]
                assert tab[pt][r]>=addr(r,v.r)
                assert tab[pt][s]>=v.edge(r,s)
            for site,fee in evidence:
                assert fee<h
                assert profiles[site].floor(fee)==fee
                assert tab[r][site]>=fee
                assert all(tab[pt][site]>=fee for pt in rt)
                stat['lower_fees']+=1
            c,rv,q=insert(b,rt,p,addr(p,d+1),g)
            ca=w.encode(c,check=False)
            assert ca[q(p)][p]==addr(p,d)
            assert all(ca[pt][q(p)]>=addr(q(p),d) for pt in rv)
            stat['width']=max(stat['width'],len(c))
            stat['dual']+=1
    return dict(stat)


if __name__=='__main__':
    import sys
    print(transport())
    print(history(*map(int,sys.argv[1:])))
