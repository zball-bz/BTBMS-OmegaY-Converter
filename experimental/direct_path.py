"""给任意多个不同直接根，末整额只用一次。逐层看旧号和实字模板。"""

from dataclasses import dataclass
from collections import Counter
from random import Random
from functools import lru_cache
from itertools import combinations
from experimental.constant_path import Ribbon, canonical, gr
from experimental.constant_path_checks import stream, random_path
from experimental.path_profile import key, residue, body, add
from low.native_bt import _prefix, _word, bt_step


def allowed(v):
    return bool(v and v.r>0 and v.q==v.r and not v.tight and
                v.levels[-2]>0 and not v.whole)


def solve(t,bt=False):
    v=Ribbon.read(bt,t)
    if not allowed(v):
        raise ValueError("直接头、重复数或末段不在给定子类")
    return v.at(not bt)


def bumped(A,i,t):
    return gr._move(A,lambda k:k+t if k>=i else k)


def stick(b,a,i,jump):
    return b+bumped(a,i,jump)


class Full:
    def __init__(self,v,n):
        if not allowed(v) or n<1:
            raise ValueError('须有本组实际用户及正支')
        self.v=v;self.n=n
        f=v.raw()
        self.raw=f
        m=self.m=len(f)-2
        q=self.q=v.q
        parts={m:f[-1:]}
        hats={}
        for i in reversed(range(m)):
            a=f[i+1:i+2]
            b=parts[i+1]
            if v.fees[i]>=v.fees[i+1]:
                parts[i]=a+b
            else:
                p,hit=canonical(b,i)
                hats[i]=p if hit else ()
                parts[i]=stick(p,a+b,i+1,len(p)) if hit else p
        assert v.form()==((),)+parts[0]
        self.parts=parts;self.hats=hats
        self.width=len(parts[q])
        self.bar={i:u[:-1]+(u[-1][:-1],) for i,u in parts.items()}
        self.runs=[()]
        for _ in range(n+1):
            u=self.runs[-1];self.runs.append(stick(u,self.bar[q],q,len(u)))
        self.material=lru_cache(2048)(self._material)
        self.orig=gr.step(v.form(),n)
        assert self.orig[1:]==self._tight()
        assert self.orig[1:]<self.material(0,n)
        self.budget=3*(m+2)
    def _tight(self):
        q=self.q
        a=stick(self.runs[self.n],self.parts[q][:-1],q,self.n*self.width)
        for i in reversed(range(q)):
            p,hit=canonical(a,i)
            assert (p if hit else ())==self.hats[i]
            a=stick(p,(self.raw[i+1],)+a,i+1,len(p))if hit else p
        return a
    def _material(self,i,L):
        q=self.q
        if i>=q:
            u=self.bar[i]
            return stick(u,self.runs[L],q,i+len(u)-q)
        assert L==self.n
        b=self.material(i+1,L)
        p,hit=canonical(b,i)
        assert (p if hit else ())==self.hats[i]
        return stick(p,(self.raw[i+1],)+b,i+1,len(p))if hit else p
    def check(self,st):
        for i in range(self.m):
            for L in ([self.n]if i<self.q else range(self.n+1)):
                a=self.material(i,L)
                b=self.material(i+1,L)
                first=self.raw[i+1]
                if i not in self.hats:
                    assert a==(first,)+b
                else:
                    p=self.hats[i]
                    if p:
                        assert a==stick(p,(first,)+b,i+1,len(p))
                        st['diagonal' if i<self.q else 'group']+=1
                    else:assert a==bumped(b,i+1,-1)
                st["links"]+=1
    def mark(self,i):return self.budget*(i+1)
    def actual(self,F,x):
        return gr._move(F,lambda q:(1,q-x) if q>=x else (0,self.mark(q)))
    def aliases(self,x,i):
        if not i:return [()]
        a={tuple(range(1,i+1)),tuple(range(self.mark(x)-i-1,self.mark(x)-1))}
        if x>=i:
            if x<5:a.update(tuple(self.mark(j)for j in ids)for ids in combinations(range(x),i))
            else:a.update((tuple(map(self.mark,range(i))),tuple(map(self.mark,range(x-i,x)))))
        if x and i>1:
            a.add((self.mark(x-1),)+tuple(range(self.mark(x-1)+1,self.mark(x-1)+i)))
        return a
    def make(self,T,x,st):
        kits=[]
        q=self.q
        N=self.n
        assert T<key(self.material(0,N),0,())
        for i in range(self.m+1):
            for alias in self.aliases(x,i):
                lev=N if i<q else next((j-1 for j,u in enumerate(self.runs) if T<key(u,q,alias[:q])),None)
                if lev is None:continue
                a=key(self.material(i,lev),i,alias)
                if T>=a:continue
                st['eligible']+=1
                p=self.hats.get(i,())
                pos=i+1
                if i in self.hats and (not p or T<key(p,i,alias)):
                    late=alias+(self.mark(x)-1,)
                    assert T<key(self.material(i+1,lev),i+1,late)
                    st['gap'if p else 'skip']+=1
                    continue
                if p:
                    assert T[:len(p)]==key(p,i,alias)
                    st['fixed']+=1
                ext=alias+(self.mark(x),)
                if i==self.m:
                    row=self.raw[i+1][:-1]
                    template=(row,)+bumped(self.runs[lev],q,i+1-q)
                else:template=(self.raw[i+1],)+self.material(i+1,lev)
                V=key(template,pos,ext)
                kits.append((len(p),V,i))
        return kits
    def profile(self,f,st,prev=(),origin=()):
        base=len(prev);stack=list(prev);hosts=list(origin)
        for j,c in enumerate(f):
            x=base+j
            T=self.actual(body(f,j,base),x)
            stack.append(self.make(T,x,st));hosts.append(x)
            cc=self.actual((c,),x)[0]
            W=()
            for k,(p,h)in enumerate(c):
                r=x if p>=base else hosts[p]
                actualrow=(cc[k:],)+T
                for pre,V,stage in stack[p]:
                    if p<r<=p+pre:
                        st['omit']+=1
                        continue
                    u=residue(V,W)
                    assert u[0] and u[0][0][0]==(0,self.mark(p)),(self.v.label(),x,p,W,V[0])
                    assert actualrow<u,(self.v.label(),self.n,x,p,k,stage,pre,actualrow,u)
                    st['payments']+=1
                    if k and c[k-1][0]!=p:st['inside']+=1
                W=add(W,cc[k][1])
                if h[1]:self.profile(h[1],st,stack,hosts[:base]+[x]*(j+1))
                st['slots']+=1


def one(v,st,rng,rounds=4):
    if not allowed(v):return
    try:
        for n in (1,2):
            f=Full(v,n);f.check(st)
            g=gr.decode(f.orig)
            for _ in range(rounds):
                if not g:break
                A=gr.encode(g,check=False)
                f.profile(A,st);st['tables']+=1
                g=bt_step(g,rng.choice((0,1,1,2,3)))
                size=len(tuple(_word(g)))
                if size>900:break
                if size>130 or size>8 and rng.random()<0.17:
                    g=_prefix(g,rng.randrange(1,size))
        st['input']+=1
        if v.levels[-1]==0:st['zero']+=1
        if v.top:st['top']+=1
        if v.r>1:st['long']+=1
        if any(j>v.q for j in f.hats):st['self']+=1
        if any(h and j>v.q for j,h in f.hats.items()):st['nested']+=1
    except Exception:
        print("failure",v.label(),st,flush=True);raise


def run(D=2,N=4,rounds=4,seed=37):
    rng=Random(seed);st=Counter()
    for v in stream(D,N):one(v,st,rng,rounds)
    return dict(st)


def stress(D=3,N=7,Z=100,rounds=3,seed=341):
    rng=Random(seed);st=Counter()
    while st['input']<Z:
        v=random_path(rng.randint(1,D),rng.randint(4,N),rng)
        if not allowed(v) or len(v.form())>40:continue
        one(v,st,rng,rounds)
        y,b=v.terms()
        if len(b)<25:
            assert solve(y)==b and solve(b,True)==y
            st['roundtrip']+=1
    return dict(st)


def overlap(rounds=3,seed=184):
    # 早期直接号和中间自付号均强制激活。t=0 要单列。
    rng=Random(seed);st=Counter()
    for d in range(2,5):
        for t in range(d+1):
            for steep in range(2):
                for j in range(1,3):
                    a=((d+1,) if steep else ())+(d,t)
                    k=len(a)-2;q=k+1
                    p=[f"{i},{b}" for i,b in enumerate(a)]
                    for i in range(q+1,q+2+j):p.append(f"{k},{d}.{i},1")
                    p.append(f"{k},{d-1}.{q+1},0")
                    if steep:p.append("0,0")
                    v=Ribbon.parse('/'.join(p));f=Full(v,1)
                    assert f.hats[q+1] and f.hats[k]
                    assert solve(v.y())==v.bt() and solve(v.bt(),True)==v.y()
                    st['dual']+=1
                    one(v,st,rng,rounds)
    return dict(st)


if __name__=='__main__':
    import sys
    print(dict(run=run,stress=stress,overlap=overlap)[sys.argv[1]](*map(int,sys.argv[2:])))
