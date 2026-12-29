"""在投影中收起若干同值叶，区分有无第一枚隐叶的四种实际步骤。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import grades as gr,weak_y as w,raw_steps as raw
from full.third_repeat import Equal,B
from .fork_rows_cover import write,o,cn,word
from .fork_neighbor_checks import val
from .sibling_cover import compact,moved
from .equal_profiles import types,mark,quote,bound
from low.native_bt import reachable

def one(p,k):return w.extend((),p,k)

@dataclass
class State:
    z:Equal
    full:tuple
    held:dict
    pos:tuple
    f:tuple

    @property
    def hidden(self):return int(self.z.name=='crest')
    def tables(self):
        self.a,self.picks,self.index=compact(self.full,{g+j for g,(_,n)in self.held.items()for j in range(1,n+1)})
        assert len(self.a)==len(self.pos)
        self.markers={self.index[g]:(self.index[p],n) for g,(p,n)in self.held.items()}
        self.motes={}
        d=self.z.d;z=self.z
        if z.family in ('rep','self'):
            for g,a in enumerate(self.a):
                for p,h in enumerate(a):
                    if h!=one(p,d+1):continue
                    self.motes[p,g]=sum((p,u)in self.motes and a[u]==w.extend(one(p,z.j),u,z.k-1)for u in range(p+1,g))

    def cost(self,x,h):
        if not h:return ()
        z=self.z
        d=z.d
        a=self.a
        pos=self.pos
        p,u=h[0][1:]
        P=pos[p]
        def poly(addr,k):
            v=cn.price(addr,((),)*(len(a)+1),(k,))
            return tuple((e//2,()) if not e%2 else o.named(pos[i],e//2)for e,i in v)
        if z.family=='raise':
            if u==d+1 and len(h)==2:
                return bound(z,P) if x in self.markers else quote(z,P)
            if u==d+1:
                return val(d,d,P)+poly(h[1:],z.k)
            if not u:return val(d,0,P)
            return val(d,0,P)+poly(h,d)
        if u==d+1 and len(h)==2:
            if z.family!='self' or x in self.markers:return bound(z,P)
            return val(d,d,P)+word((z.k-1,)*(self.motes[p,x]+2))
        if len(h)>2 and u==z.j and (p,h[1][1]) in self.motes:
            k=h[1][1]
            return val(d,z.j-1,P)+word((z.k-1,)*self.motes[p,k])+poly(h[1:],z.k-1)
        if not u:return val(d,0,P)
        b=min(t for t in (z.j-1,z.j,d)if t>=u)
        return val(d,0,P)+poly(h,b)

    def last(self):
        if not self.pos:return -1
        g=self.picks[-1]
        n=self.held.get(g,(0,0))[1]
        return self.pos[-1]+max(0,n-self.hidden)
    def audit(self,st):
        self.tables()
        assert self.last()+1==len(self.f)
        z=self.z
        rows=[]
        for x,c in enumerate(self.f):
            price=()
            payments=[]
            for p,h in c:
                price=o.add(price,gr.key(h,x))
                payments.append((p,price))
            rows.append(payments)
        for g,(p,n)in self.held.items():
            s=self.pos[self.index[g]];u=self.pos[self.index[p]]
            assert self.full[g][p]==one(p,z.d+1)
            if self.hidden:
                assert rows[s][-1]==(u,bound(z,u)),(s,u,rows[s],bound(z,u),self.f[s])
                assert self.f[s][-1][1]==z.form()[1][-1][1] or z.family=='self'
                if z.family=='self':
                    h=z.k-1,(((s,B),),)
                    assert self.f[s][-1][1]==h
            for j in range(1,n+1):
                assert w.bad_root(self.full[g+j])==(p if z.family=='raise' else g)
                assert all(not c[g+j]for c in self.full[g+j+1:])
            for j in range(1,n+1-self.hidden):
                assert self.f[s+j]==mark(z,s+j,s,u),(g,p,s,u,self.f[s+j],mark(z,s+j,s,u))
                st['markers']+=1
        for x,c in enumerate(self.a):
            old=()
            for h in sorted(set(c)):
                if not h:continue
                W=self.cost(x,h)
                assert old<W,(x,c,old,W,h)
                old=W
            for p,h in enumerate(c):
                if not h:continue
                W=self.cost(x,h)
                k=self.pos[x]
                while k>self.pos[p]:
                    k=next((r for r,L in rows[k]if L>=W),-1)
                assert k==self.pos[p],(x,p,c,h,W,self.pos)
                st['paid']+=1
        return self

    def unroll_high(self,c,g,t,n,st,verify):
        """末裸本来向 p，取它的支以后还要给每个 g 补一个下一主点。"""
        d=self.z.d
        u=self.pos[c];v=self.pos[-1];dx=v-u
        assert self.f[v][-1]==(u,B)
        F=gr.step(self.f,2*n+1)
        pairs=list(self.pos[c:-1])
        width=len(pairs)
        pos=self.pos[:c]+tuple(a+i*dx for i in range(2*n+2)for a in pairs)
        for j in range(n):
            i=c+j*(width+1)
            x=pos[i+width]
            p=pos[i]
            cap=pos[-width]
            M=quote(self.z,p)
            assert x<cap
            z=gr.strength(F[x],x)
            assert z==M,(x,p,z,M,F[x])
            F=write(F[:cap+1],x,M,1,verify)
            pos=pos[:i+width+1]+(cap,)+tuple(y+cap-x for y in pos[i+width+1:-width])
            st['insert']+=1
        pos=pos[:c+(n+1)*(width+1)]
        return F,pos
    def open(self,g,n,st,verify):
        z=self.z
        p,num=self.held[g]
        h=self.held.copy()
        if num==1:del h[g]
        else:h[g]=(p,num-1)
        root=p if z.family=='raise' else g
        h=moved(h,root,len(self.full)-1-root,n)
        raw_target=raw.step(self.full,n)
        c=self.index[root]
        base=self.pos[c]
        st['open_'+z.family]+=1
        F=self.f
        if num==1 and self.hidden:
            st['last_'+z.family]+=1
            if z.family=='raise':
                F,pos=self.unroll_high(c,g,p,n,st,verify)
            else:
                i=self.pos[-1]
                parent=self.pos[self.index[p]]
                D=gr.step(F,len(raw_target)+6)
                cap=D[:-1]+(D[-1][:-1]+((parent,B),),)
                F=gr.step(cap,n+1)
                pos=self.pos[:-1]+tuple(i+j*(i-parent)for j in range(n+1))
        else:
            if z.family in ('self','rep'):
                D=gr.step(F,len(raw_target)+6)
                F=D[:-1]+(D[-1][:-1]+((base,B),),)
            dx=len(F)-1-base
            F=gr.step(F,n)
            pos=self.pos+tuple(j*dx+x for j in range(1,n+1)for x in self.pos[c:])
        return State(z,raw_target,h,pos,F)

    def move(self,n,st,verify=False):
        target=raw.step(self.full,n)
        z=self.z
        g=self.picks[-1]
        if g in self.held:
            out=self.open(g,n,st,verify)
        else:
            k=w.bad_root(self.full[-1])
            h=moved(self.held,k,len(self.full)-1-k,n)
            if not n or k<0:
                out=State(z,target,h,self.pos[:-1],self.f)
                st['erase']+=1
            else:
                c=self.index[k]
                x=len(self.a)-1
                base=self.pos[c]
                delta=self.pos[-1]-base
                pos=self.pos[:-1]+tuple(p+j*delta for j in range(1,n+1)for p in self.pos[c:-1])
                out=State(z,target,h,pos,())
                out.tables()
                assert out.a==raw.step(self.a,n)
                W=max((self.cost(x,b) for b in out.a[x][c:]),default=())
                assert W<self.cost(x,self.a[-1][c]),(c,self.a[-1],out.a[x],W,self.cost(x,self.a[-1][c]))
                out.f=write(self.f,base,W,n,verify)
                st['walk']+=1
        out.tables()
        out.f=out.f[:out.last()+1]
        assert out.f<self.f
        if verify:
            assert reachable(gr.decode(self.f),gr.decode(out.f))
            st['cert']+=1
        st['steps']+=1
        return out

def start(z):
    return State(z,w.encode(z.y()),{1:(0,z.m)},(0,1),z.form())

def run(d=2,N=48,seed=927,L=43):
    rng=Random(seed)
    st=Counter()
    pool=list(types(d))
    for i in range(N):
        a=rng.choice(pool)
        z=Equal(a.a,a.b,rng.randint(2,4))
        for n in (0,1,2):
            r=start(z)
            path=[]
            try:
                for j in range(L):
                    r.audit(st)
                    if not r.full:break
                    b=n if not j else 0 if len(r.f)>76 or len(r.full)>30 else rng.choice((0,0,0,0,1,1,2))
                    path.append(b)
                    check=not i%5 and j<2 or len(r.f)<30 and not st['steps']%31
                    r=r.move(b,st,check)
                st[z.family]+=1
            except:
                print('err',z,z.spec,n,path,'slots',r.pos,'marks',r.held,flush=True)
                print('pub',str(r.a)[:270],flush=True)
                print('bt',gr.format_compact(r.f)[:499],flush=True)
                raise
    print(st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

