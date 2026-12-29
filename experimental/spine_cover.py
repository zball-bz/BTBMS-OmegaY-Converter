"""递降次数串的实际 Y 步和 BT 非连续选位。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import raw_steps as rw
from experimental.fork_rows_cover import o,word,write
from experimental.fork_series_cover import Cover,cn,channel,one
from experimental.spine import Spine,gr,Event,w,Block,level

def plus(pref,tail):
    if not tail:return pref
    while pref and pref[-1]<tail[0]:pref=pref[:-1]
    return pref+tail

@dataclass(frozen=True)
class Part:
    head:tuple[int,...]
    d:int
    blocks:tuple[Block,...]
    plus:bool=False

    def cost(self,base,u):
        b=self.blocks[-1]
        return plus(plus(base,word(self.head)),(o.named(u,self.d),)+word(level(b)))

def parts(s,n):
    todo=[]
    j=0
    while j<len(s.steps):
        k=j
        while k<len(s.steps)and s.steps[k].plain:k+=1
        P=tuple(q.height for q in s.steps[j:k])
        if k==len(s.steps):
            if P[-1]:raise ValueError('末位正次数先作共尾归纳')
            todo.append(Part(P[:-1],-1,()))
            break
        d=s.steps[k].d
        j=k+1
        while j<len(s.steps)and not s.steps[j].plain and s.steps[j].d==d:j+=1
        q=tuple(u.q for u in s.steps[k:j])
        if j==len(s.steps):
            todo.append(Part(P,d,q+(q[-1],)*n,True))
        else:
            todo.append(Part(P,d,q))
    return tuple(todo)

def base_of(plan,owners,pos):
    z=()
    for i,h in enumerate(owners):
        z=plan[i].cost(z,pos[h])
    return z

def start(s,n,cert=False,limit=500000):
    plan=parts(s,n)
    assert plan and plan[0].d>=0
    last=plan[-1]
    leaf=last.plus
    unit=last.blocks[-1].span(last.d)if leaf else 1
    top=plan[-1 if leaf else -2]
    def extra(i,j):
        st=plan[i]
        q=st.blocks[j]
        return q.m-1+int(q.high(st.d)and(st is not top or j+1<len(st.blocks)))
    spare=sum(int(st.d>=0 and bool(st.head))+sum(bool(extra(i,j))for j in range(len(st.blocks)))for i,st in enumerate(plan))
    width=n+int(top.blocks[-1].high(top.d))+spare+(0 if leaf else len(last.head))
    a=rw.step(s.table(),n)
    f=gr.step(s.form(),width)
    slots=tuple(range(len(f)))
    def insert(j,W,m):
        nonlocal f,slots
        g=slots[j]
        cap=slots[-unit]
        gap=cap-g
        if limit and cap+gap*m>=limit:raise ValueError("展示用的选位跨度超过设置")
        assert gap>0
        f=write(f[:cap+1],g,W,m,cert)
        slots=slots[:j+1]+tuple(g+gap*k for k in range(1,m+1))+tuple(p+gap*m for p in slots[j+1:-unit])
    types={}
    anchors=[]
    owners=()
    for i,stage in enumerate(plan):
        if stage.d<0:
            anchors.extend([owners]*(len(stage.head)+n+1))
            break
        p0=plus(base_of(plan,owners,slots),word(stage.head))
        if stage.head:
            insert(len(anchors),p0,len(stage.head))
            anchors.extend([owners]*len(stage.head))
        d=stage.d
        for j,q in enumerate(stage.blocks):
            u=len(anchors)
            types[u]=q
            anchors.extend([owners]*(1+q.m))
            m=extra(i,j)
            if not m:continue
            extra_tail=q.tail if m==q.m else q.tail[:-1]
            price=(o.named(slots[u],d),)+word(((q.h,)if q.h else ())+extra_tail)
            insert(u+1,plus(p0,price),m)
        owners=owners+(u,)
    assert len(anchors)==len(a)==len(slots),(len(anchors),len(a),len(slots),s,n)
    return State(plan,a,f[:slots[-1]+1],slots,types,tuple(anchors))

@dataclass
class State:
    plan:tuple[Part,...]
    a:tuple
    f:tuple
    pos:tuple
    types:dict[int,Block]
    owners:tuple

    live=Cover.live
    check=Cover.check

    def features(self):
        self.ps=[]
        self.last=[]
        self.gam={}
        self.high={}
        self.inactive={}
        self.base={}
        self.head={}
        for x,c in enumerate(self.a):
            names=self.owners[x]
            s=self.plan[len(names)]
            key=cn.summary(tuple(h if self.owners[i]==names else ()for i,h in enumerate(c)))
            self.ps.append(key)
            self.last.append(s.d>=0 and key[:len(s.head)]==s.head)
            if names not in self.base:
                self.base[names]=base_of(self.plan,names,self.pos)
                self.head[names]=plus(self.base[names],word(s.head))
            if s.d<0:assert key<=s.head
            scans={}
            for p,h in enumerate(c):
                if not self.last[p]:continue
                parent=self.owners[p]
                s=self.plan[len(parent)]
                d=s.d
                if parent not in scans:
                    scans[parent]=plus(self.head[parent],(o.token,)if not d else ())
                high=h==one(p,d+1)
                if high:
                    q=self.types[p]
                    quota=[]
                    for g in range(p+1,x):
                        if (p,g) not in self.gam:continue
                        if not q.tail or c[g]<channel(p,q.j,g,0):continue
                        k=c[g][-2][2]
                        assert c[g]==channel(p,q.j,g,k)
                        while quota and quota[-1]<k:quota.pop()
                        quota.append(k)
                    if q.tail:assert tuple(quota)<q.tail
                    self.gam[p,x]=tuple(quota)
                alive=high or p in self.types and any(c[g]and a[p]==one(p,d+1)for g,a in enumerate(self.a[p+1:x],p+1))
                self.high[p,x]=alive
                self.inactive[x,p]=scans[parent]
                if alive and h and h[0][1]==p:
                    scans[parent]=plus(self.head[parent],(o.named(self.pos[p],d),))
                if h==one(p,d):
                    n=1+(self.types[p].tail.count(d)if alive and self.types[p].high(d)else 0)
                    scans[parent]=plus(scans[parent],((d,()),)*n)

    def price(self,h,x):
        if not h:return ()
        p,u=h[0][1:]
        names=self.owners[p]
        s=self.plan[len(names)]
        d=s.d
        def poly(y,D,budget=()):
            values=cn.price(y,(budget,)*(x+1),D)
            return tuple((t//2,())if not t%2 else o.named(self.pos[i],t//2)for t,i in values)
        if not self.last[p]:
            return plus(self.base[names],poly(h,s.head+((d+1,) if d>=0 else ()),self.ps[p]))
        if self.live(p,x):
            q=self.types[p]
            z=plus(self.head[names],(o.named(self.pos[p],d),))
            if not u:return z
            if u==d+1 and len(h)==2:
                return z+word((d,)*bool(d)+(q.tail if q.high(d)else(0,)))
            if q.tail and u==q.j and len(h)>2 and (p,h[1][1])in self.gam:
                k=h[1][1]
                return z+word((q.h,)*bool(q.h))+poly(h[1:],q.tail,self.gam[p,k])
            b=min(t for t in (q.h,q.j,d,q.r)if t>=u)
            return z+poly(h,(b,))
        return plus(self.inactive[x,p],poly(h,(d,)))

    def verify(self,st):
        self.check()
        for x,c in enumerate(self.a):
            here=self.owners[x]
            prev=()
            for j,h in enumerate(sorted(set(c))):
                if not h:continue
                v=h[0][1]
                up=self.owners[v]
                assert up==here[:len(up)],(x,h,up,here)
                fee=self.price(h,x)
                assert fee>prev,(x,h,up,here,prev,fee,c)
                prev=fee
                if len(up)<len(here):
                    assert fee<=self.base[here[:len(up)+1]],(x,h,up,here,fee,self.base)
                    st['inherited']+=1
                st['fees']+=1

    def move(self,n,cert=False):
        x=len(self.a)-1
        c=w.bad_root(self.a[x])
        v=rw.step(self.a,n)
        older={k:q for k,q in self.types.items()if k<x}
        if c<0 or not n:
            pos=self.pos[:-1]
            return State(self.plan,v,self.f[:pos[-1]+1]if pos else (),pos,older,self.owners[:-1])
        g=self.pos[c]
        dx=self.pos[-1]-g
        fpos=self.pos[:-1]+tuple(p+i*dx for i in range(1,n+1)for p in self.pos[c:-1])
        roles={**older,**{k+i*(x-c):q for i in range(1,n+1)for k,q in older.items()if k>=c}}
        names=self.owners[:-1]+tuple(tuple(p+i*(x-c)if p>=c else p for p in u)for i in range(1,n+1)for u in self.owners[c:-1])
        z=State(self.plan,v,(),fpos,roles,names)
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
        z.f=f[:fpos[-1]+1]
        return z

def samples(D,N,seed=1309):
    rng=Random(seed)
    for _ in range(N):
        pts=[]
        hi=D
        for H in sorted(rng.sample(range(1,D+1),k=rng.randint(2,min(D,4))),reverse=True):
            if rng.randrange(3)==1:pts.append(Event(rng.randint(H,hi)))
            groups=[]
            for _ in range(1+(rng.randrange(4)==0)):
                h=rng.randrange(H)
                gamma=tuple(sorted(rng.choices(range(h+1),k=rng.randrange(3)),reverse=True))
                groups.append(Block(h,gamma,rng.randrange(h,H)))
            pts.extend(Event(H,b)for b in sorted(groups,reverse=True))
            hi=H-1
        if rng.randrange(2) or pts[-1]==pts[-2]:
            pts.extend(Event(r)for r in sorted(rng.choices(range(hi+1),k=rng.randrange(3)),reverse=True))
            pts.append(Event(0))
        yield Spine(tuple(pts))

def run(D=3,N=60,seed=1309):
    rng=Random(seed+100)
    st=Counter()
    for s in samples(D,N,seed):
        for n in (0,1,2):
            script=[]
            try:
                y=start(s,n,False)
                st['cases']+=1
                st['max']=max(st['max'],len(y.f))
                for j in range(43):
                    if not y.a:break
                    y.verify(st)
                    a=rng.choice((0,0,0,1,1,1,2,2,3)) if len(y.f)<=350 and len(y.a)<=25 else 0
                    script.append(a)
                    y=y.move(a,len(y.f)<45 and not st['steps']%271)
                    st['steps']+=1
                    st['positive']+=int(a>0)
                y.verify(st)
            except Exception:
                print('FAIL',s.label(),n,script,st,flush=True)
                raise
    print(D,st)

if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))
