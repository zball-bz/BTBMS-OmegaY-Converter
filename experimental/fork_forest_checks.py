"""整组前缀按同层子树读。检验后体次序、上界及重新开户时旧组的连带复制。"""
from __future__ import annotations
from collections import Counter
from random import Random
from functools import lru_cache
from experimental.fork_forest import Forest,gr,w,append,charges,letter,G,B
from experimental.fork_forest_cover import o,word,samples,raw
from experimental.fork_neighbor_checks import val
from low.native_bt import bt_step,_prefix,_word

def cut(s,x):
    f=[()]*(x+1)
    append(f,x,s.d,s.blocks)
    for e in s.leaves:f.append(((x,letter(len(f),e)),))
    return tuple(f[x+1:])

def approx(d,H,q,p,t):
    f=[]
    z=p
    for j in range(t+1):
        f.extend(gr._move(H,lambda a:a+z-p))
        if j<t:
            f.extend(charges(d,z,p+len(f)+1,q,False))
            z=p+len(f)
        elif not q.high(d):
            f.extend(gr._move((G(d,0),),lambda a:a+p+len(f)if a else z))
    return tuple(f)

def cap(d,H,q,p,T):
    length=1+len(T)//(q.span(d)+len(H))
    lo,hi=-1,length
    assert T<=approx(d,H,q,p,hi),(p,T,H,q)
    while hi>lo+1:
        k=(hi+lo)//2
        if T<=approx(d,H,q,p,k):hi=k
        else:lo=k
    return hi

class Observer:
    def __init__(self,z,n):
        self.z=z
        self.n=n
        d=z.d
        self.d=d
        self.t=gr.step(z.form(),n)
        if z.leaves:
            self.S=z.blocks
            self.L=z.leaves
        else:
            self.S=z.blocks
            self.L=()
        self.lookup=lru_cache(maxsize=3600)(self._lookup)
        self.history=lru_cache(maxsize=640)(self._history)

    def _history(self,i,p):
        k=min(len(self.S),i)
        f=[()]*(p+1)
        append(f,p,self.d,self.S[:k])
        for e in self.L[:i-k]:f.append(((p,letter(len(f),e)),))
        return tuple(f[p+1:])

    def _lookup(self,p,T):
        d=self.d
        assert T<=gr._move(self.t[1:],lambda a:a+p)
        i=0
        while T>=self.history(i+1,p):
            i+=1
            assert i<len(self.S)+len(self.L)
        H=self.history(i,p)
        assert T[:len(H)]==H
        if i<len(self.S):
            q=self.S[i]
            k=cap(d,H,q,p,T)
            if not self.L and i==len(self.S)-1:assert k<=self.n
        else:
            q=self.L[i-len(self.S)]
            rest=T[len(H):]
            k=0
            if rest:
                for b,h in rest[0]:
                    if b!=p or h!=(q-1,()):break
                    k+=1
                if i==len(self.S)+len(self.L)-1:assert k<=self.n+1
        return i,k,q,H

    def check(self,f,stat,st=(),path=()):
        start=len(st)
        stack=list(st)
        context=list(path)
        d=self.d
        for i,c in enumerate(f):
            x=start+i
            j=i+1
            while j<len(f)and f[j]and f[j][0][0]>=x:j+=1
            T=f[i+1:j]
            idx,k,q,H=self.lookup(x,T)
            stat['sites']+=1
            # 保存各层祖先是否在 x 以后的一段固定根块内
            stack.append([idx,k,q,H,None])
            context.append(x)
            def drop(m):
                j0,s,t,h,_=stack[m]
                assert s and (idx,k)<(j0,s),(j0,s,idx,k,t,x,T,self.z)
                assert T<=gr._move(approx(d,h,t,m,s-1),lambda i:i+x-m)
                stat['drops']+=1
            v=()
            for u,(p,h)in enumerate(c):
                v=o.add(v,gr.key(h,x))
                assert v<(o.named(x,d),)
                stat['slots']+=1
                j0,s,t,h0,g=stack[p]
                # p 和列 x 在同层；或 x 落在一枚已知组的某个附高内
                r=x if p>=start else context[p]
                exceptional=p<r<=p+len(h0)

                if exceptional:
                    stat['exempt']+=1
                    if r!=x:stat['inside']+=1
                elif isinstance(t,int):
                    assert v<word((t-1,)*(s+1))or t==1 and v==(B,)
                    stat['pure']+=1
                else:
                    high=t.high(d)
                    bound=val(d,d,p)+(word(t.tail)if high else(B,))
                    assert v<=bound
                    if v==bound:
                        assert u+1==len(c)
                        if high:drop(p)
                        else:
                            if not s:assert not T
                            stack[x][4]=p
                            stat['full']+=1
                if g is not None:
                    j1,cnt,a,_,_=stack[g]
                    E=val(d,a.h,g)+word(a.tail)
                    if not cnt:assert v==(B,)
                    else:
                        assert v<=E
                        if v==E:
                            rest=c[u+1:]
                            assert all(w==g for w,_ in rest)
                            D=v
                            for _,entry in rest:D=o.add(D,gr.key(entry,x))
                            lim=max(E,val(d,a.r,g))
                            assert D<=lim
                            if D==lim:drop(g)
                            stat['back']+=1
                if h[1]:self.check(h[1],stat,stack,context[:start]+[x]*(i+1))

def run(d,N=100,seed=246):
    rng=Random(seed+1)
    st=Counter()
    for z in samples(d,N,seed):
        for n in (1,2,3):
            obs=Observer(z,n)
            t=gr.decode(obs.t)
            for i in range(56):
                if not t:break
                f=gr.encode(t,check=False)
                try:obs.check(f,st)
                except Exception:
                    print('FAIL',z.label(),n,i,o.disp(f)[:480],st,flush=True)
                    raise
                st['tables']+=1
                t=bt_step(t,rng.choice((0,0,0,1,1,2,2,3)))
                size=len(tuple(_word(t)))
                if size>950:break
                if size>105 or size>10 and rng.random()<.065:
                    t=_prefix(t,rng.randint(1,size-1))
    print(d,st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

