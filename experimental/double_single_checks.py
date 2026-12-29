"""双对后接单对时，额外选列、实际复制、降长与不同价定义址的移动。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from random import Random
from collections import Counter
from full import raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import bt_step,_word,_prefix
from experimental.fork_rows_cover import write,word,o,cn
from experimental.low_fork_lower import insert
try:
    from experimental.double_single import Fusion,points,one,double,bare,gr,w
except ModuleNotFoundError:
    from double_single import Fusion,points,one,double,bare,gr,w


def base(d,h,p):
    return (o.named(p,d),)+(((h,()),) if h else ())


def seed(v,n,cert=True):
    a=raw.step(v.table(),n)
    m=v.m+1
    f=v.code(n if v.width==1 else 2*n+1)
    slots=tuple(range(len(f)))
    if v.width>1:
        for j in range(n+1):
            stop=slots[-v.m-1]
            f=f[:stop+1]
            k=j*(v.m+v.width)
            p,g=slots[k:k+2]
            gap=stop-g
            W=base(v.d,v.h,p)+word(v.tail[:-1])
            f=write(f,g,W,v.width-1,cert)
            slots=(slots[:k+2]+tuple(g+gap*i for i in range(1,v.width))+
                   tuple(x+gap*(v.width-1)for x in slots[k+2:-m]))
    assert len(slots)==len(a)
    return State(v,a,f[:slots[-1]+1],slots)


@dataclass
class State:
    v:Fusion
    a:tuple
    f:tuple
    pos:tuple

    def chart(self):
        v=self.v
        self.gam={}
        for x,c in enumerate(self.a):
            for p,h in enumerate(c):
                if h!=one(p,v.d+1):continue
                q=[]
                for t in range(p+1,x):
                    if (p,t) not in self.gam:continue
                    h=c[t]
                    if h<double(p,v.h,t,0):continue
                    k=w.degree(h)
                    assert h==double(p,v.h,t,k)
                    while q and q[-1]<k:q.pop()
                    q.append(k)
                assert tuple(q)<=v.tail,(v,p,x,q)
                self.gam[p,x]=tuple(q)

    def price(self,h):
        if not h:return ()
        v=self.v
        p,k=h[0][1:]
        if not k:return base(v.d,0,self.pos[p])
        if k==v.d+1:
            assert len(h)==2
            return base(v.d,v.d,self.pos[p])+(bare,)
        if (k==v.j and len(h)>2 and (p,h[1][1]) in self.gam):
            g=h[1][1]
            q=self.gam[p,g]
            assert q<v.tail
            prefix=base(v.d,v.h,self.pos[p])
            seq=cn.price(h[1:],(q,)*(g+1),v.tail)
        else:
            prefix=base(v.d,0,self.pos[p])
            d=min(t for t in (v.d,v.r,v.j,v.h,*v.low)if t>=k)
            seq=cn.price(h,((),)*(p+1),(d,))
        return prefix+tuple((t//2,()) if t%2==0 else o.named(self.pos[u],t//2)for t,u in seq)

    def check(self):
        assert len(self.a)==len(self.pos)
        assert self.pos[-1]+1==len(self.f)
        self.chart()
        nodes=[]
        for x,c in enumerate(self.f):
            assert not c or c[0][1]!=bare
            row=[]
            u=()
            for g,h in c:
                u=o.add(u,gr.key(h,x))
                row.append((g,u))
            nodes.append(row)
        for x,c in enumerate(self.a):
            for g,h in enumerate(c):
                if not h:continue
                i=self.pos[x]
                price=self.price(h)
                while i>self.pos[g]:
                    i=next((q for q,t in nodes[i]if t>=price),-1)
                assert i==self.pos[g],(self.v,x,g,h,price,self.pos,o.disp(self.f[:9]))
        return self

    def move(self,n,cert=True):
        self.check()
        c=w.bad_root(self.a[-1])
        x=len(self.a)-1
        a=raw.step(self.a,n)
        if c<0 or not n:
            pos=self.pos[:-1]
            return State(self.v,a,self.f[:pos[-1]+1]if pos else (),pos)
        W=max(self.price(h)for h in a[x][c:])
        assert W<self.price(self.a[x][c])
        g=self.pos[c]
        width=self.pos[x]-g
        f=write(self.f,g,W,n,cert)
        pos=self.pos[:-1]+tuple(u+j*width for j in range(1,n+1)for u in self.pos[c:-1])
        return State(self.v,a,f[:pos[-1]+1],pos)


def upper(D=2,L=2,M=2,runs=2,seedno=1214):
    rng=Random(seedno)
    stat=Counter()
    for v in points(D,L,M):
        stat['points']+=1
        for n in range(3):
            t=seed(v,n,n==0).check()
            stat['starts']+=1
            stat['width']=max(stat['width'],len(t.f))
            for rep in range(runs):
                z=t
                for i in range(20):
                    if not z.a:break
                    k=0 if len(z.f)>90 or len(z.a)>22 else rng.choice((0,0,1,2))
                    z=z.move(k,n==0 and rep==0 and i<3)
                    stat['steps']+=1
    return dict(stat)


def E(v,s,p):
    if s==1:return base(v.d,v.h,p)+word(v.tail)
    return base(v.d,v.low[s-2],p)


@lru_cache(maxsize=4096)
def bound(v,n,x):
    return gr._move(v.code(n)[1:],lambda k:k+x)


def physical(v,n,f,count,stack=()):
    start=len(stack)
    stack=list(stack)
    for t,col in enumerate(f):
        x=t+start
        end=next((u for u in range(t+1,len(f))if not f[u]or f[u][0][0]<x),len(f))
        body=f[t+1:end]
        assert body<=bound(v,n,x)
        l=0
        while True:
            q=v.rows(x+l*(v.m+1))
            if body[l*(v.m+1):(l+1)*(v.m+1)]!=q[:-1]+(q[-1][:-1],):break
            l+=1
        assert l<=n
        node=[l,[]]
        stack.append(node)
        count['positions']+=1
        W=()
        for k,(p,h) in enumerate(col):
            W=o.add(W,gr.key(h,x))
            C=base(v.d,v.d,p)+(bare,)
            assert W<=C
            count['slots']+=1
            if W==C:
                assert k+1==len(col)
                count['full']+=1
                node[1].append((p,x))
            for path in stack[p][1]:
                j=len(path)-1
                root=path[0]
                cap=E(v,j,root)
                assert W<=cap,(v,n,x,p,j,path,cap,W)
                if W!=cap:continue
                # 赋实际前缀栈，并擦去模板里恰给本父的整段。
                B=v.rows()[j]
                tail=B[len(v.fee(0,j)):]
                if j==v.m:tail=tail[:-1]
                target=tuple((path[a],b)for a,b in tail)
                R=col[k+1:]
                assert R<=target,(v,col,k,path,target)
                count['hits']+=1
                if p!=col[0][0]:count['switch']+=1
                if R==target:
                    if j<v.m:
                        node[1].append(path+(x,))
                        count['chain']+=1
                    else:
                        assert l<stack[root][0]
                        count['drop']+=1
            if h[1]:
                physical(v,n,h[1],count,stack)


def histories(D=2,L=2,M=2,runs=2,seedno=1436):
    stat=Counter()
    rng=Random(seedno)
    for v in points(D,L,M):
        stat['points']+=1
        for n in range(4):
            for _ in range(runs):
                b=gr.decode(v.code(n))
                for step in range(35):
                    if not b:break
                    physical(v,n,gr.encode(b,check=False),stat)
                    b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                    size=len(tuple(_word(b)))
                    if size>900:break
                    if size>145 or size>9 and rng.random()<.1:
                        b=_prefix(b,rng.randint(1,size-1))
                    stat['terms']+=1
    return dict(stat)


def transport(D=2,L=2,M=2):
    stat=Counter()
    for v in points(D,L,M):
        p=v.width+v.m
        y=w.step(v.y(),6)[:6*p+1]
        right=tuple(range(2*p,len(y),p))
        hs=tuple(range(p+1,2*p))
        prices=tuple(double(p,v.h,x,k)for x,k in zip(hs,v.tail))+tuple(one(p,k)for k in v.low)
        assert len(hs)==len(prices)
        for j in range(v.width-1,len(hs)):
            g=hs[j]
            a,rs,f=insert(y,right,g,prices[j])
            b,rt,q=insert(a,rs,p,one(p,v.d+1),f(g))
            # 各个完整移动像，包括早于付款者的各高点。
            root=q(f(p))
            A,prof=w.packed(b,check=False)
            for k,u in enumerate(hs):
                x=q(f(u))
                assert A[x][root]==one(root,v.d+1)
                e=w.moved(prices[k],p,root-p)
                if k>=j and k<v.width:
                    e=double(root,v.h,x,v.tail[k])
                assert all(A[t][x]>=e for t in rt)
            for t in (root,)+rt:
                assert A[t][p]>=one(p,v.d)
                assert A[t][g]
                for i,u in enumerate(hs[:j]):
                    assert A[t][u]>=prices[i]
                    stat['earlier']+=1
            if j==v.width-1:
                if v.tail[-1]:
                    fee=w.extend(prices[j],right[0],v.tail[-1]-1)
                    assert prof[right[0]].floor(fee)==fee
                    assert all(A[t][right[0]]>=fee for t in rt)
                    stat['positive']+=1
                else:
                    fee=prices[j-1] if j else one(p,v.h)
                    assert all(A[t][right[0]]>=fee for t in rt)
                    stat['zero']+=1
            stat['scripts']+=1
            stat['widest']=max(stat['widest'],len(b))
    return dict(stat)


if __name__=='__main__':
    print(transport())
    print(histories())
    print(upper())
