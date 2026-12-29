"""根上的多个分叉组如何在末位依次进入普通状态。"""
from __future__ import annotations
from dataclasses import dataclass,replace
from random import Random
from collections import Counter
from full.embedding import bt_standard
from full import raw_steps as raw
from experimental.fork_series_cover import Cover,o,cn,word,write
from experimental.fork_forest import Forest,attach,append,one,gr,w,letter,B,Block

def raw_y(s):
    order=[]
    st=[]
    for i,c in enumerate(s.a):
        order.append(len(st))
        def fix(h):
            if not h:return ()
            return tuple((m,order[q],k)for m,q,k in h[:-1])+(w.END,)
        d={j:fix(h)for j,h in zip(order,c)}
        p=order[-1]
        st.append(tuple(d.get(i,())for i in range(p)))
        t=s.pending[i]
        attach(st,p,s.d,t[0])
        for k in t[1]:st.append(st[p]+(one(p,k),)+((),)*(len(st)-p-1))
    return tuple(st)


def raw_b(s,p,i):
    st=[()]*(p+1)
    q,leaves=s.pending[i]
    append(st,p,s.d,q)
    for j in leaves:st.append(((p,letter(len(st),j)),))
    return tuple(st[p+1:])


@dataclass
class State:
    d:int
    a:tuple
    f:tuple
    pos:tuple
    types:dict
    pending:tuple
    cold:tuple
    head=()
    live=Cover.live

    @classmethod
    def make(cls,z):
        return cls(z.d,((),),z.form(),(0,),{},((z.blocks,z.leaves),),((),))

    def features(self):
        Cover.features(self)
        for (x,p),w0 in self.inactive.items():
            if self.cold[p]is not None:continue
            if not w0 or w0[0][0]==self.d and not w0[0][1]:
                self.inactive[x,p]=((self.d,o.token[1]),)+w0

    def price(self,h,x):
        if not h:return ()
        p=h[0][1]
        if self.cold[p]is None:return Cover.price(self,h,x)
        a=self.cold[p]
        vals=cn.price(h,((),)*(x+1),a[-1:])
        return word(a[:-1])+tuple((t//2,())if not t%2 else o.named(self.pos[i],t//2)for t,i in vals)

    def check(self,stats):
        assert len(self.a)==len(self.pos)==len(self.cold)==len(self.pending)
        self.features()
        rows=[]
        for z,c in enumerate(self.f):
            q=[]
            val=()
            for p,h in c:
                val=o.add(val,gr.key(h,z))
                q.append((p,val))
            rows.append(q)
        for i,c in enumerate(self.a):
            z=self.pos[i]
            band=raw_b(self,z,i)
            assert self.f[z+1:z+len(band)+1]==band,(self.pending[i],z,self.pos,o.disp(self.f)[:240])
            assert z+1+len(band)<=self.pos[i+1] if i+1<len(self.pos) else z+1+len(band)==len(self.f)
            values={}
            for p,h in enumerate(c):
                if not h:continue
                if p==h[0][1]and self.cold[i]is not None:
                    assert self.cold[p]is not None
                    assert (self.cold[p]<self.cold[i] or self.cold[p]==self.cold[i]and w.degree(h)<self.cold[p][-1])
                val=self.price(h,i)
                values[h]=val
                u=z
                while u>self.pos[p]:
                    u=next((q for q,v in rows[u]if v>=val),-1)
                assert u==self.pos[p],(self.pos,p,i,h,val,u,o.disp(self.f)[:340],self.types,self.cold)
            costs=[values[v]for v in sorted(values)]
            assert all(x<y for x,y in zip(costs,costs[1:])),(c,costs)
            stats['charges']+=len(values)
        return self

    def release_leaf(self,n,cert):
        x=len(self.a)-1
        f=self.f
        p=self.pos[-1]
        a,b=self.pending[-1]
        k=b[-1]-1
        extra=len(self.cold[-1])+1
        cut=gr.step(f,extra+n)
        cap=cut[:-1]+(cut[-1][:-1]+((p,B),),)
        if cert:
            assert bt_standard(gr.decode(cap))
        gap=len(cap)-1-p
        f=gr.step(cap,n)
        pos=self.pos[:-1]+tuple(p+i*gap for i in range(n+1))
        tmp=self.a+(self.a[x]+(one(x,k+1),),)
        pending=self.pending[:-1]+((a,b[:-1]),)*(n+1)
        cold=self.cold[:-1]+tuple((k,)*(extra+l+1)for l in range(n+1))
        return State(self.d,raw.step(tmp,n),f,pos,self.types,pending,cold)

    def release_block(self,n,cert):
        x=len(self.a)-1
        blocks=self.pending[-1][0]
        q=blocks[-1]
        d=self.d
        p=self.pos[-1]
        a=list(self.a)
        attach(a,x,d,(q,))
        a=raw.step(a,n)
        types=self.types.copy()
        u0=0
        high=q.high(d)
        tasks=[q.m-1+int(high and i<n)for i in range(n+1)]
        spare=sum(bool(m)for m in tasks)
        width=len(self.f)-p-1
        cnt=n+int(high)+spare
        f=gr.step(self.f,cnt)
        assert len(f)==p+width*(cnt+1), (cnt,width,p,len(f),o.disp(self.f)[:200])
        slots=[]
        pend=[]
        for j in range(cnt+1):
            if high and j==cnt:break
            u=p+width*j
            g=u+width-int(not high)
            slots.extend((u,g)if not high else(u,))
        if high:slots.append(p+width*cnt)
        slots=tuple(slots)
        for j,m in enumerate(tasks):
            p,g=slots[u0:u0+2]
            types[x+u0]=q
            pend.append((blocks[:-1],()))
            pend.extend([((),())]*q.m)
            if m:
                # 用最右预备的首个高点。常规组最后还有 G。
                cap=slots[-1]
                gap=cap-g
                f=f[:cap+1]
                W=(o.named(p,d),)+word((q.h,)*bool(q.h)+(q.tail if high else q.tail[:-1]))
                f=write(f,g,W,m,cert)
                unit=1 if high else 2
                slots=slots[:u0+2]+tuple(g+gap*l for l in range(1,m+1))+tuple(t+m*gap for t in slots[u0+2:-unit])
            u0+=q.m+1
        return State(d,a,f[:slots[-1]+1],self.pos[:-1]+slots,types,self.pending[:-1]+tuple(pend),
                     self.cold[:-1]+(None,)*u0)

    def advance(self,n,cert=False):
        if self.pending[-1][1]:return self.release_leaf(n,cert)
        if self.pending[-1][0]:return self.release_block(n,cert)
        x=len(self.a)-1
        c=w.bad_root(self.a[x])
        v=raw.step(self.a,n)
        older={k:q for k,q in self.types.items()if k<x}

        if c<0 or not n:
            pos=self.pos[:-1]
            length=pos[-1]+len(raw_b(self,pos[-1],x-1))+1 if pos else 0
            return State(self.d,v,self.f[:length],pos,older,self.pending[:-1],self.cold[:-1])
        g=self.pos[c]
        dx=self.pos[-1]-g
        fpos=self.pos[:-1]+tuple(p+i*dx for i in range(1,n+1)for p in self.pos[c:-1])
        roles={**older,**{k+i*(x-c):q for i in range(1,n+1)for k,q in older.items()if k>=c}}
        z=State(self.d,v,(),fpos,roles,self.pending[:-1]+self.pending[c:-1]*n,
                self.cold[:-1]+self.cold[c:-1]*n)
        z.features()
        W=()
        for i in range(n):
            r=c+i*(x-c)
            y=r+(x-c)
            val=max(z.price(h,y)for h in v[y][r:y])
            val=tuple((t,gr._move(b,lambda p:(0,p[1]-i*dx)if not p[0]and p[1]>=g+i*dx else p))for t,b in val)
            W=max(W,val)
        assert W<self.price(self.a[x][c],x),(W,c,self.types,self.a[x],self.price(self.a[x][c],x),n)
        f=write(self.f,g,W,n,cert)
        z.f=f[:fpos[-1]+len(raw_b(z,fpos[-1],len(fpos)-1))+1]
        return z

def samples(d,N,seed=418):
    rng=Random(seed)
    def group():
        h=rng.randint(0,d)
        r=rng.randint(h,d)
        t=tuple(sorted(rng.choices(range(h+1),k=rng.randrange(3)),reverse=True))
        return Block(h,t,r)
    for _ in range(N):
        yield Forest(d,tuple(sorted((group()for i in range(rng.randint(1,4))),reverse=True)),
            tuple(sorted(rng.choices(range(1,d+2),k=rng.choice((0,1,1,2))),reverse=True)))

def run(d=1,N=120,seed=847):
    rng=Random(seed+164)
    st=Counter()
    for v in samples(d,N,seed):
        y,b=v.y(),v.bt()
        assert w.standard(y)and bt_standard(b)
        assert v==Forest.read(True,b)==Forest.read(False,y)==Forest.parse(v.label())
        for n in (0,1,2):
            u=State.make(v)
            path=[]

            try:
                for i in range(72):
                    if not u.a:break
                    u.check(st)
                    r=raw_y(u)
                    k=n if not i else rng.choice((0,0,0,0,0,1,1,1,1,2,2)) if len(r)<=24 and len(u.f)<125 else 0
                    path.append(k)
                    old=u
                    kind='leaves'if u.pending[-1][1]else 'blocks'if u.pending[-1][0]else 'ordinary'
                    cert=not st['moves']%143 and len(u.f)<55
                    u=u.advance(k,cert)
                    assert raw.step(r,k)==raw_y(u),(raw.step(r,k),raw_y(u))
                    assert u.f<old.f
                    if cert:assert bt_standard(gr.decode(u.f))
                    st[kind]+=1
                    st['moves']+=1
                    st['positive']+=int(k>0)
                u.check(st)
            except Exception:
                print('FAIL',v.label(),n,path,st,flush=True)
                raise
    return st
if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))

