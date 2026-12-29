"""非自身用户费用允许引用任意早期的直接号。多次分开根。"""
from experimental.constant_path import Ribbon,w,gr,plus,canonical,close
from experimental import m_open as o
from experimental.fan import L,K,opt,bare
from experimental.fan_drop import bill
from collections import Counter
from random import Random
from low.native_bt import _prefix,_word,bt_step,show_bt
from dataclasses import dataclass
from functools import cached_property

@dataclass(frozen=True)
class Plan:
    r:Ribbon
    def __post_init__(self):
        r=self.r
        if r.q!=r.r or r.r<1 or r.whole or not r.levels[-2]:raise ValueError('直接头或重复方向不合')
        H=r.s[r.q-1]
        if any(w.root(h)>=i or h>=r.s[r.q] for i,h in enumerate(r.s)if i>r.q):raise ValueError('有自付、过高或缺用户')
    @property
    def q(self):return self.r.q
    @property
    def m(self):return len(self.r.s)-self.q-1
    @property
    def levels(self):return self.r.levels
    @cached_property
    def raw(self):return self.r.raw()
    def strips(self,n):
        r=self.r;q=self.q;m=self.m
        f=r.raw()[q+1:]
        if n:
            core=f[:-1]+(f[-1][:-1],)
            extension=()
            for j in range(n):extension+=gr._copy(core,q,(m+1)*j)
            U=extension+gr._copy(f[:-1],q,(m+1)*n)
        else:U=f
        V={};T={q:U}
        for j in range(q-1,-1,-1):
            v,hit=canonical(U,j)
            V[j]=v if hit else ()
            U=v+gr._copy((self.raw[j+1],)+U,j+1,len(v)) if hit else v
            T[j]=U
        full=gr.step(r.form(),n)if n else r.form()
        assert ((),)+U==full,(r.label(),n,gr.decode(((),)+U),gr.decode(full))
        return T,V
    def classify(self,n,f,st):
        T,V=self.strips(n)
        W=self.r.fees[self.q:]
        def prices(h,ids):return tuple((d,())if i<0 else o.named(ids[i],d)for d,i in h)
        def scan(f,history):
            nodes=list(history)
            for i,c in enumerate(f):
                x=len(nodes)
                end=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
                body=f[i+1:end]
                assert body<=gr._copy(T[0],0,x)
                roles=[()];actors=[];resets=[];A=()
                for j,(p,h)in enumerate(c):
                    A=o.add(A,gr.key(h,x));y=nodes[p]
                    assert A<=prices(W[0],(None,)*self.q+(p,))
                    for ids,P in y['prefix']:
                        if A<P:continue
                        k=len(ids)
                        if A==P and j+1==len(c) and x>p+len(V[k]):
                            expected=gr._move(T[k+1],lambda r:x+r-k-1 if r>k else (ids+(p,))[r])
                            assert body<=expected,(x,p,k,ids,body,expected)
                            roles.append(ids+(p,));st['stage']+=1
                        else:
                            assert x<=p+len(V[k])
                            target=gr._move(V[k],lambda r:p+r-k if r>=k else ids[r])
                            right=next((t for t in range(x-p,len(target))if target[t][0][0]<x),len(target))
                            assert c==target[x-p-1]and body==target[x-p:right],(p,k,x,c,target[x-p-1],len(body),right-x+p)
                            st['fixed']+=1
                    if A==prices(W[0],(None,)*self.q+(p,)):
                        assert j+1==len(c)
                        for ids,cnt in y['final']:actors.append((ids+(p,x),cnt))
                    for ids,cnt in y['actors']:
                        k=len(ids)-self.q-1
                        cap=prices(W[k],ids)
                        assert A<=cap,(x,p,k,A,cap)
                        if A==cap:
                            target=gr._move((T[self.q][k][len(W[k]):],),lambda r:ids[r]if r<len(ids)else x+r-len(ids))[0]
                            assert c[j+1:]<=target,(x,p,k,c[j+1:],target)
                            if c[j+1:]==target:
                                if k<self.m:actors.append((ids+(x,),cnt))
                                else:
                                    assert cnt>0
                                    bound=gr._move(T[self.q][:(self.m+1)*cnt],lambda r:ids[r]if r<self.q else x+r-self.q)
                                    assert body<bound,(x,p,k,body,bound)
                                    st['renew']+=1
                            st['hits']+=1
                    st['slots']+=1
                prefix=[];final=[]
                for ids in roles:
                    k=len(ids)
                    while k<self.q and not V[k]:ids+=(-1,);k+=1
                    if k<self.q:
                        M=gr._move(V[k],lambda r:ids[r]if r<k else x+r-k)
                        P=tuple((d,())for d in self.r.levels[:k+1])
                        if body>=M and A<P:
                            assert body[:len(M)]==M
                            prefix.append((ids,P))
                    else:
                        U=gr._move(T[k],lambda r:ids[r]if r<k else x+r-k)
                        assert body<=U,(x,ids,body,U)
                        z=0
                        while z<n and len(body)>=(self.m+1)*(z+1)and body[:(self.m+1)*(z+1)]==U[:(self.m+1)*(z+1)]:z+=1
                        final.append((ids,z));st['final']+=1
                        if any(i>=0 for i in ids):st['active']+=1
                nodes.append(dict(actors=actors,final=final,prefix=prefix))
                for _,(_,t)in c:
                    if t:scan(t,nodes)
        scan(f,[])

def sample(rng,R=4,D=4,M=4):
    q=rng.randint(1,R)
    d=tuple(sorted((rng.randint(1,D)for _ in range(q)),reverse=True))
    d+= (rng.randint(0,d[-1]),)
    v=[plus((),i,k)for i,k in enumerate(d)]
    def grow(a,start,d):
        for j in range(start,len(v)):
            if v[j]<a:continue
            for e in range(d):
                t=plus(a,j,e)
                if t>v[j]:continue
                if t<v[q] and t<=v[-1]:yield t
                yield from grow(t,j+1,e)
    for i in range(rng.randint(1,M)):
        old=tuple(grow((),0,d[0]+1))
        hot=tuple(a for a in old if a>=v[q-1])
        if hot and rng.random()<0.8:old=hot
        v.append(rng.choice(old))
    return Plan(Ribbon(tuple(v)))

def run(N=100,seed=226):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        plan=sample(rng);r=plan.r
        try:
            _,V=plan.strips(0)
            st['levels',sum(bool(t)for t in V.values())]+=1
            y,b=r.terms()
            if len(b)<40:assert Ribbon.from_bt(b)==r
            for n in (1,2):
                b=bt_step(r.bt(),n);path=[]
                for k in range(15):
                    if not b:break
                    plan.classify(n,gr.encode(b,check=False),st)
                    j=rng.choice((0,0,1,1,2));path.append(j);b=bt_step(b,j)
                    l=len(tuple(_word(b)))
                    if l>1300:break
                    if l>350 or l>24 and rng.randrange(13)==0:
                        i=rng.randrange(1,l);b=_prefix(b,i);path.append(-i)
                    st['tables']+=1
            st['word']+=1
            if r.s[r.q+1]>=r.s[r.q-1]:st['hot']+=1
            if r.fees[r.q+1]==r.fees[r.q][:-1]:st['top']+=1
        except:print(r.label(),r.y(),show_bt(r.bt())[:500],flush=True);raise
    return st
if __name__=='__main__':print(run())

def read(t,bt=False):
    r=Ribbon.from_bt(t)if bt else Ribbon.from_y(t)
    if r is None or r.at(bt)!=tuple(t):raise ValueError('不在常前段')
    return Plan(r)

def to_bt(y):return read(y).r.bt()
def to_y(b):return read(b,True).r.y()

def alternating(length=4,step=1,t=0):
    d=tuple(max(1,(length-i)*step)for i in range(length))+(t,)
    a=tuple(plus((),i,k)for i,k in enumerate(d))
    f=tuple(plus((),i,d[i]-1)for i in reversed(range(length)))
    return Plan(Ribbon(a+f))

def extremes(length=6):
    st=Counter()
    for k in range(1,length+1):
        plan=alternating(k)
        f=plan.r.form();st['max']=len(f);st['cells']+=len(f)
        for n in (1,2,3):
            plan.classify(n,gr.step(f,n),st)
            st['n']+=1
    return st
