"""直接孩子参与分叉时，检查标列打开后形成的新位置和跨缝覆盖。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import grades as gr,raw_steps as raw,weak_y as w
from full.embedding import bt_standard
from low.native_bt import reachable
from .fork_rows_cover import write,word,cn,o
from .direct_user import Visit,cases,one,two,B

def tab(a):
    return tuple(tuple(w.pairs(h)for h in c)for c in a)

def initial(z,n,cert=True):
    # None 是 z 本身，() 为寻常点，其余为已经释放的点
    a=raw.step(w.encode(z.y()),n)
    f=z.form()
    if z.rep:
        q=gr.step(f,n+4)
        f=gr.step(q[:-1]+(q[-1][:-1]+((2,B),),),n)
    elif z.plus or not z.ijk[2]:f=gr.step(f,n)
    if cert:
        b=gr.decode(f)
        assert bt_standard(b) and reachable(z.bt(),b)
    if z.plus:
        pos=tuple(i*4+e for i in range(n+1)for e in (0,2,3))
        state=((),(),None)*(n+1)
    else:
        pos=(0,)+tuple(range(2,2*n+4))
        state=((),)+((),None)*(n+1)
    return Cover(a,f,pos,state,z,n)

@dataclass
class Cover:
 a:tuple
 f:tuple
 pos:tuple
 state:tuple
 z:Visit
 n:int

 def price(self,h):
    if not h:return ()
    p,u=h[0][1:]
    a,pos=self.a,self.pos
    z=self.z
    d=z.d
    D=z.D
    i,j,k=z.ijk
    def poly(h,e):
        val=cn.price(h,((),)*(h[0][1]+1),(e,))
        return tuple((t//2,())if t%2==0 else o.named(pos[q],t//2)for t,q in val)
    if self.state[p]:
        e,y=self.state[p]
        return word((D,)+(e,)*y)+poly(h,e)
    v=(o.named(pos[p],d),)
    if not u:return v
    if u==D and len(h)==2:return word((D,))
    if len(h)>2 and u==j and (k<j or not z.plus):
        g=h[1][1]
        if a[g][p]==one(p,D) and not self.state[g]:
            t=k-int(not z.plus)
            assert t>=0
            n=sum(a[s][p]==one(p,D) and a[g][s]==two(p,j,s,t)
                 for s in range(p+1,g) if self.state[s]==())
            assert n<=self.n and (not z.plus or not n)
            return v+word(((j-1,)*int(j>1))+(t,)*n)+poly(h[1:],t)
    if u==D:
        g=h[1][1]
        assert self.state[g]
        return (o.named(pos[g],d),)+poly(h[1:],d)
    return v+poly(h,min(s for s in (j-1,j,d,i-1)if s>=u))
 def check(self,cnt,verbose=False):
    a,f,pos,state=self.a,self.f,self.pos,self.state
    assert len(a)==len(pos)==len(state) and (not pos or pos[-1]+1==len(f))
    nodes=[]
    for x,c in enumerate(f):
        if c:assert c[0][1]!=B
        pp=[];v=()
        for p,h in c:
            v=o.add(v,gr.key(h,x))
            pp.append((p,v))
        nodes.append(pp)
    for x,c in enumerate(a):
        if state[x]is None:
            p=w.bad_root(c)
            assert p==x-1
            assert c==a[p]+(one(p,self.z.t),)
            assert f[pos[x]]==self.z.M(pos[p],pos[x])
            assert nodes[pos[p]][-1][1]==word((self.z.D,))
            assert state[p]==()
            assert all(not h[x] for h in a[x+1:])
            cnt['hold']+=1
            continue
        prev=()
        for h in sorted(set(c)):
            if h:
                if len(h)>2 and h[0][2]==self.z.D and self.state[h[1][1]]:
                    u,g=h[0][1],h[1][1]
                    for t in range(g+1,x):
                        if a[t][u]!=one(u,self.z.D) or state[t]!=():continue
                        assert c[g]<two(u,self.z.D,g,0) or c[t]<two(u,self.z.D,t,0)
                cur=self.price(h)
                assert cur>prev,(x,w.pairs(h),cur,prev)
                prev=cur
        for i,h in enumerate(c):
            if not h:continue
            assert state[i] is not None
            price=self.price(h)
            y=pos[x]
            while y>pos[i]:
                y=next((p for p,u in nodes[y] if u>=price),-1)
                cnt['links']+=1
            assert y==pos[i],(x,i,w.pairs(h),y,pos[i],price)
            cnt['claims']+=1

 def move(self,r,cnt,cert=True):
    x=len(self.a)-1
    c=w.bad_root(self.a[-1])
    a=raw.step(self.a,r)
    f,p,s=self.f,self.pos,self.state
    if c<0 or not r:
        p=p[:-1];f=f[:p[-1]+1] if p else ();s=s[:-1]
        cnt['zero']+=1
    else:
        gap=p[-1]-p[c]
        if s[-1] is None:
            assert c==x-1
            if self.z.t:
                e=self.z.t-1
                b=max((v[1]+1 for v in s[:c]if v),default=0)
                large=gr.step(f,b+r+1)
                cap=large[:-1]+(large[-1][:-1]+((p[c],B),),)
                f=gr.step(cap,r)
                s=s[:c]+tuple((e,b+l)for l in range(r+1))
            else:
                f=gr.step(f,r)
                s=s[:c]+((-1,0),)*(r+1)
            if cert:assert reachable(gr.decode(self.f),gr.decode(f))
            cnt['open']+=1
        else:
            W=max(self.price(h)for h in a[x][c:])
            assert W<self.price(self.a[x][c]),(W,c,w.pairs(self.a[x][c]))
            f=write(f,p[c],W,r,cert)
            s=s[:-1]+s[c:-1]*r
            cnt['regular']+=1
        p=p[:-1]+tuple(t+l*gap for l in range(1,r+1) for t in p[c:-1])
        f=f[:p[-1]+1]
    assert f<self.f
    cnt['steps']+=1
    return Cover(a,f,p,s,self.z,self.n)

def run(D=3,N=40,S=1,seed=1959):
 cnt=Counter();rng=Random(seed)
 for z in cases(D):
    assert bt_standard(z.bt()) and w.standard(z.y()),z
    cnt[z.name]+=1
    for n in range(4):
        q=initial(z,n,True)
        try:q.check(cnt)
        except:print('INITIAL',z,n,tab(q.a),gr.format_compact(q.f),q.pos,flush=True);raise
        for t in range(S):
            h=q;path=[]
            for k in range(N):
                if not h.a:break
                r=0 if len(h.f)>33 else rng.choice((0,0,0,1,1,2,3))
                path.append(r)
                try:
                    u=h.move(r,cnt,cert=not t and k%4==0)
                    u.check(cnt)
                except:
                    print("error",z,n,path,tab(h.a),h.pos,h.state,gr.format_compact(h.f),flush=True)
                    if 'u'in locals():print("after",tab(u.a),u.pos,u.state,gr.format_compact(u.f),flush=True)
                    raise
                h=u
 print(cnt)
if __name__=='__main__':
 import sys
 run(*map(int,sys.argv[1:]))

