"""完整独立组数 I 以及下一组真支号的严格界。"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from random import Random
from full.lower_row import Bundle,Batch,w,gr
from .bundle_checks import score,quote,restored,rel,body,o,word
from .bundle_cover import sample,strength
from low.native_bt import bt_step,_word,_prefix

def shifted(t,x):
    return gr._move(t,lambda j:x+j)

class Profile:
    def __init__(self,v,n,st):
        self.v=v
        z=v.unit; self.z=z
        self.stats=st
        self.n=n
        self.top=gr.step(v.form(),n)
        self.blocks=tuple(Batch(v.a,v.items,k).form()[1:] for k in range(1,v.copies+1))
        self.table={}

    def bound(self,I,j):
        if (I,j)not in self.table:
            self.table[I,j]=gr.step(((),)+self.blocks[I],j)[1:]
        return self.table[I,j]

    def measure(self,T,x):
        for I,G in enumerate(self.blocks):
            b=shifted(G,x)
            if T<b:break
            assert T[:len(G)]==b
        else:
            assert self.v.leaf
            return self.v.copies,self.n
        if T<shifted(self.bound(I,0),x):return I,0
        lo,hi=0,1
        while T>=shifted(self.bound(I,hi),x):
            assert hi<=2*len(T)+sum(map(len,T))+2,(self.v,I,x,T,hi)
            lo,hi=hi,2*hi
        while lo+1<hi:
            j=(lo+hi)//2
            if T<shifted(self.bound(I,j),x):hi=j
            else:lo=j
        return I,hi

    def audit(self,t):
        st=self.stats; z=self.z
        m=z.m;Imax=self.v.copies
        last=z.last
        def rec(f,anc,inside=()):
            stack=list(anc)
            start=len(stack)
            for t0,c in enumerate(f):
                x=t0+start
                T=body(f,t0,start)
                assert T<=shifted(self.top[1:],x)
                I,k=self.measure(T,x)
                if I==Imax-1 and not self.v.leaf:assert k<=self.n+1
                boundary=x+I*len(self.blocks[0])
                stack.append([I,k,boundary,T,None])
                st['positions']+=1
                W=()
                for j,(p,h) in enumerate(c):
                    W=o.add(W,gr.key(h,x))
                    r,b,idx,old,info=stack[p]
                    fixed=p in inside or p>=start and x<=idx
                    st['slot']+=1
                    if fixed:st['fixed']+=1
                    cap=strength(z.first,p)
                    assert W<=cap
                    if not fixed:
                        if r==Imax:
                            assert self.v.leaf>2 and W<word((self.v.leaf-3,)*(self.n+2)),(r,b,p,x,h,c,old)
                            st['leaf']+=1
                        elif m==z.hidden:
                            if last.phase=='+':
                                assert W<=cap[:-1]
                                if W==cap[:-1]:
                                    assert j==len(c)-1 and (I,k)<(r,b),(I,k,r,b,p,x,c)
                                    st['direct']+=1
                            else:
                                assert W<quote(last,p,b+1)
                    if W==cap:
                        assert j==len(c)-1
                        u,t1=score(z,p,x,T)
                        if u==m:
                            assert fixed and T==z.group(p,x)[1:],(z,p,x,c,I,u,T)
                        elif u==m-1 and not fixed:
                            if last.phase=='=':
                                assert t1<=b,(p,x,r,b,u,t1)
                                st['alias_bound']+=1
                            elif last.phase=='-':
                                assert t1<=b+1,(z,p,x,r,b,u,t1)
                                st['neg_bound']+=1
                        if not fixed:stack[x][-1]=(p,u,t1)
                        st['full']+=1
                    if info:
                        a,u,j0=info
                        if p>=start and x<=p+u-z.hidden:
                            assert not T
                        else:
                            t=z.labels[u]
                            if t.phase=='-':
                                assert W<quote(t,a,j0)
                            else:
                                E=quote(t,a)
                                assert W<=E
                                if W==E:
                                    tail=c[j+1:]
                                    if t.phase=='=':
                                        ref=restored(z,t,a,p,x)
                                        R=tuple(it for it in ref if it[0]==a)
                                        assert tail<=R
                                        if tail==R:
                                            assert score(z,a,x,T)<(u,j0)
                                            st['alias']+=1
                                    else:
                                        ref=t.row(a,p,x)[:-1]
                                        R=tuple(it for it in ref if it[0]==a)
                                        assert tail<=R
                                        if tail==R:
                                            p0=p+(u-z.hidden)+1
                                            assert old[p0-p-1]==t.row(a,p,p0)[:-1]
                                            assert rel(T,x,(a,p))<=rel(body(old,p0-p-1,p+1),p0,(a,p))
                                            assert (I,k)<=tuple(stack[a][:2])
                                            if u==m-1:
                                                assert (I,k)<tuple(stack[a][:2]),(z,x,a,p,I,k,stack[a][:2])
                                                st['drop']+=1
                    if h[1]:
                        added=tuple(j0 for j0 in range(start,x) if x<=stack[j0][2])
                        rec(h[1],stack,inside+added)
        rec(t,())

def check(a=4,N=42,L=31,m=5,seed=712):
    rng=Random(seed)
    st=Counter()
    for i,u in enumerate(sample(a,m,N,rng)):
        labels=u.items if i%3 else u.items[:1]
        k=rng.randint(1,4)
        leaf=0 if i%2 else rng.randint(3,a)
        z=Batch(a,labels,k,leaf)
        for n in (1,2,3):
            p=Profile(z,n,st)
            b=bt_step(z.bt(),n)
            path=[n]
            for j in range(L):
                if not b:break
                t=gr.encode(b,check=False)
                try:p.audit(t)
                except:
                    print('bad',z,path,gr.format_compact(t)[:430],flush=True);raise
                st['tables']+=1
                s=rng.choice([0,0,0,1,1,2])
                path.append(s)
                b=bt_step(b,s)
                u=len(tuple(_word(b)))
                if u>500 or u>20 and rng.random()<.11:b=_prefix(b,rng.randint(8,min(170,u)))
        st['terms']+=1
    print(st)
if __name__=='__main__':
    import sys
    check(*map(int,sys.argv[1:]))

