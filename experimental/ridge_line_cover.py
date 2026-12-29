"""首个高点和一枚同价叶的实际覆盖及转向普通区。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import grades as gr,raw_steps as raw,weak_y as w
from full.embedding import bt_standard
from low.native_bt import reachable
from experimental.fork_rows_cover import write,word,cn,o
from experimental.direct_user import Visit,cases,one,two,B,letter,total
from experimental.dormant_copy import J,K
from experimental.direct_user_cover import tab
from experimental import ridge

from .ridge_line import RidgeLine as Fall,RepeatBlocks

def values(m):
 for D in range(1,m+1):
    for c in range(D+4,Fall(D+2,1).H+1):
        yield Fall(D+2,c)

def initial(z,n,cert=False):
 v=z.local
 a=raw.step(w.encode(z.y()),n)
 f=z.form()
 if v.rep:
    q=gr.step(f,n+6)
    f=gr.step(q[:-1]+(q[-1][:-1]+((1,B),),),n)
 else:f=gr.step(f,n)
 if cert:
    u=gr.decode(f)
    assert bt_standard(u) and reachable(z.bt(),u)
 if v.plus:pos=tuple(x for i in range(n+1) for x in (2*i,2*i+1,-1))
 else:pos=(0,)+tuple(x for i in range(n+1)for x in(i+1,-1))
 return West(v,n,a,f,pos)

@dataclass
class West:
 v:Visit
 n:int
 a:tuple
 f:tuple
 pos:tuple
 low:tuple=()
 def info(self):
    v=self.v
    a=self.a
    d=v.d
    self.g={}
    self.pending=set()
    self.rank={}
    for i,c in enumerate(a):
        if self.pos[i]<0:
            p=self.g[i-1]
            assert c==a[i-1]+(one(p,d+1),)
            self.pending.add(i-1)
            continue
        for p,h in enumerate(c):
            if h==one(p,d+1):
                assert i not in self.g and all(u<h for u in c[p+1:])
                self.g[i]=p
                self.rank[i]=1+sum(c[j]>=two(p,d+1,j,d) and self.g.get(j)==p for j in range(p+1,i))
 def price(self,h,x):
    if not h:return ()
    p,u=h[0][1:]
    a,pos=self.a,self.pos
    v=self.v
    d=v.d;D=v.D
    i,j,k=v.ijk
    def poly(h,e):
        val=cn.price(h,((),)*(h[0][1]+1),(e,))
        return tuple((t//2,())if t%2==0 else o.named(pos[q],t//2)for t,q in val)
    V=(o.named(pos[p],d),)
    if self.low and self.low[p] is not None and u<D:
        e,j=self.low[p]
        return word((e,)*j)+poly(h,e)
    if not u:return V
    if u==D and len(h)==2:
        if x in self.pending:return V+(gr.key(J(d,0),0),)
        return V+word((d,)*(self.rank[x]+3))
    if len(h)>2 and u==j and (k<j or not v.plus):
        g=h[1][1]
        if self.g.get(g)==p and g in self.pending:
            t=k-int(not v.plus)
            assert t>=0
            n=sum(self.g.get(s)==p and a[g][s]==two(p,j,s,t)
                 for s in range(p+1,g) if s in self.pending)
            assert n<=self.n and (not v.plus or not n)
            return V+word(((j-1,)*int(j>1))+(t,)*n)+poly(h[1:],t)
    if u==D:
        g=h[1][1]
        assert g not in self.pending,(g,h,v,self.pending)
        return V+word((d,)*self.rank[g])+poly(h[1:],d)
    return V+poly(h,min(s for s in (j-1,j,d,i-1)if s>=u))
 def check(self,cnt):
    a,f,pos=self.a,self.f,self.pos
    self.info()
    assert len(pos)==len(a) and (not f or max(pos)+1==len(f))
    nodes=[]
    for x,c in enumerate(f):
        if c and not self.low:assert c[0][1]!=B
        pp=[];v=()
        for p,h in c:
            v=o.add(v,gr.key(h,x))
            pp.append((p,v))
        nodes.append(pp)
    for x,c in enumerate(a):
        if pos[x]<0:
            assert all(not h[x] for h in a[x+1:])
            cnt['hidden']+=1
            continue
        if x in self.pending:
            p=self.g[x]
            assert f[pos[x]][-1]==(pos[p],J(self.v.d,pos[x]))
            assert nodes[pos[x]][-1][1]==self.price(c[p],x)
        prev=()
        for h in sorted(set(c)):
            if h:
                cur=self.price(h,x)
                assert cur>prev,(x,w.pairs(h),cur,prev)
                prev=cur
        for i,h in enumerate(c):
            if not h:continue
            assert pos[i]>=0
            val=self.price(h,x)
            y=pos[x]
            while y>pos[i]:
                y=next((p for p,u in nodes[y] if u>=val),-1)
                cnt['links']+=1
            assert y==pos[i],(x,i,w.pairs(h),y,pos[i],val)
            cnt['claims']+=1
 def move(self,n,cnt,cert=False):
    c=w.bad_root(self.a[-1]);x=len(self.a)-1
    a=raw.step(self.a,n)
    f,p=self.f,self.pos
    low=self.low
    if p[-1]<0:
        r=p[self.g[c]]
        z=p[c];d=self.v.d
        k=len(a)+6
        col=f[z][:-1]+((r,(d,())),)*k
        if n:col+=((r,B),)
        f=f[:z]+(col,)
        if n:f=gr.step(f,n+1)
        p=p[:c]+tuple(z+j*(z-r)for j in range(n+1))
        f=f[:p[-1]+1]
        if cert:assert reachable(gr.decode(self.f),gr.decode(f))
        if low:
            t=self.g[c]
            low=low[:t]+(None,)+low[t+1:c]+(None,)*(n+1)
        cnt['release']+=1
    elif c<0 or not n:
        p=p[:-1];f=f[:max(p)+1] if p else ()
        if low:low=low[:-1]
        cnt['delete']+=1
    else:
        W=max(self.price(h,x)for h in a[x][c:])
        assert W<self.price(self.a[x][c],x)
        f=write(f,p[c],W,n,cert)
        delta=p[x]-p[c]
        p=p[:-1]+tuple(i+j*delta if i>=0 else -1 for j in range(1,n+1)for i in p[c:-1])
        f=f[:max(p)+1]
        if low:low=low[:-1]+low[c:-1]*n
        cnt['regular']+=1
    assert f<self.f
    cnt['steps']+=1
    return West(self.v,self.n,a,f,p,low)

def blocks(z,n=0,cert=False):
    a=w.encode(z.y())
    f=z.form()
    v=Visit(z.a,0,z.a+2)
    if not z.next_leaf:
        return West(v,n,a,f,(0,)+tuple(x for i in range(z.m)for x in (i+1,-1)))
    if z.next_leaf==2:raise ValueError('末叶是零次时用普通算术')
    a=raw.step(a,n)
    k=z.next_leaf-3
    q=gr.step(f,n+2)
    f=gr.step(q[:-1]+(q[-1][:-1]+((0,B),),),n)
    if cert:assert reachable(z.bt(),gr.decode(f))
    pos=[];low=[]
    for i in range(n+1):
        root=(z.m+1)*i
        pos.append(root);low.append((k,i))
        for j in range(z.m):
            pos.extend((root+j+1,-1));low.extend((None,None))
    return West(v,n,a,f,tuple(pos),tuple(low))

def direct(D=3,S=30,N=30,seed=224):
    rng=Random(seed)
    stat=Counter()
    for u in range(S):
        a=rng.randint(3,D+2)
        m=rng.randrange(1,5)
        z=RepeatBlocks(a,m,rng.choice((0,rng.randint(3,a))))
        b=z.bt()
        assert bt_standard(b) and w.standard(z.y())
        assert RepeatBlocks.read(True,b)==RepeatBlocks.read(False,z.y())==z
        stat['cases']+=1
        for n in range(4):
            t=blocks(z,n,True)
            t.check(stat)
            path=[]
            for i in range(N):
                if not t.a:break
                r=0 if len(t.f)>34 or len(t.a)>26 else rng.choice((0,0,0,1,1,2))
                path.append(r)
                try:
                    keep=t
                    t=t.move(r,stat,cert=i%7==0)
                    t.check(stat)
                except:
                    print('fail',z,n,path,tab(keep.a),gr.format_compact(keep.f),keep.pos,keep.low,flush=True)
                    print('new',tab(t.a),gr.format_compact(t.f),t.pos,t.low,flush=True)
                    raise
    print(stat,flush=True)

def run(D=3,runs=4,N=36,seed=19):
 rng=Random(seed);cnt=Counter()
 for z in values(D):
    cnt[z.local.name]+=1
    for n in range(4):
        q=initial(z,n,True)
        try:q.check(cnt)
        except:print('INIT',z,n,tab(q.a),gr.format_compact(q.f),q.pos,flush=True);raise
        for t in range(runs):
            h=q;path=[]
            for i in range(N):
                if not h.a:break
                r=0 if len(h.f)>28 or len(h.a)>27 else rng.choice((0,0,0,1,1,2,2,3))
                path.append(r)
                try:
                    u=h.move(r,cnt,cert=not t and i%8==0)
                    u.check(cnt)
                except:
                    print('fail',z,n,path,tab(h.a),h.pos,gr.format_compact(h.f),flush=True)
                    if 'u'in locals():print('new',tab(u.a),u.pos,gr.format_compact(u.f),flush=True)
                    raise
                h=u
 print(cnt,flush=True)
if __name__=='__main__':
 import sys
 (direct if sys.argv[1:2]==['blocks'] else run)(*map(int,sys.argv[2:] if sys.argv[1:2]==['blocks'] else sys.argv[1:]))

