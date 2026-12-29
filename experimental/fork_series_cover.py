"""不同组首尾相接时的真实覆盖检查。可跳过未选列。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import raw_steps as raw
from experimental.fork_rows_cover import word,write,o
from experimental.fork_series import Series,Block,B,gr,one,channel,cn

def start(v,n,cert=True,limit=100000,head=()):
    if not v.blocks and not v.end:raise ValueError("单独一枚高孩子使用对角公式")
    from experimental.fork_prefix import at_bt,at_y
    d=v.d
    a=raw.step(at_y(v.table(),head),n)
    initial=at_bt(v.form(),head)
    groups=v.blocks+(v.end,)*n if v.end else v.blocks
    if v.end:groups+=(v.end,)
    reps=[q.m-1+int(q.high(d) and (not v.end or i<len(groups)-1))for i,q in enumerate(groups)]
    spare=sum(bool(z) for z in reps)+int(bool(head))
    unit=v.end.span(d) if v.end else 1
    if v.end:
        f=gr.step(initial,n+int(v.end.high(d))+spare)
    else:
        width=n+spare
        q=gr.step(initial,width+3+len(v.blocks[-1].tail))
        p=len(initial)-2
        f=gr.step(q[:-1]+(q[-1][:-1]+((p,B),),),width)
    slots=tuple(range(len(f)))
    if head:
        x=len(f)-unit
        f=f[:x+1]
        n0=(len(head)+x-1)//x
        assert gr.strength(f[-1],x)>word(head)
        f=write(f,0,word(head),n0,cert)
        slots=tuple(i+x*n0 for i in slots[:x])
    types={}
    u=0
    for q,amount in zip(groups,reps):
        types[u+len(head)]=q
        if amount:
            p,g=slots[u:u+2]
            cap=slots[-unit]
            f=f[:cap+1]
            gap=cap-g
            if limit and len(f)+gap*amount>limit:raise ValueError("演示位移过宽")
            fee=q.tail if q.high(d)else q.tail[:-1]
            W=(o.named(p,d),)+word(((q.h,)if q.h else ())+fee)
            f=write(f,g,word(head)+W,amount,cert)
            slots=(slots[:u+2]+tuple(g+l*gap for l in range(1,amount+1))+
                   tuple(x+gap*amount for x in slots[u+2:-unit]))
        u+=1+q.m
    return Cover(d,a,f[:slots[-1]+1],tuple(range(len(head)))+slots,types,head)


@dataclass
class Cover:
    d:int
    a:tuple
    f:tuple
    pos:tuple
    types:dict[int,Block]
    head:tuple=()

    def live(self,p,x):
        return self.high.get((p,x),False)

    def price(self,h,x):
        if not h:return ()
        d=self.d
        p,u=h[0][1:]
        a=self.a
        pos=self.pos
        def poly(y,D,budget=()):
            values=cn.price(y,(budget,)*(x+1),D)
            return tuple((t//2,()) if not t%2 else o.named(pos[i],t//2)for t,i in values)
        if not self.last[p]:
            return poly(h,self.head+(d+1,),self.ps[p])
        prefix=word(self.head)
        if self.live(p,x):
            q=self.types[p]
            z=prefix+(o.named(pos[p],d),)
            if not u:return z
            if u==d+1 and len(h)==2:
                return z+word((d,)*bool(d)+(q.tail if q.high(d) else (0,)))
            if q.tail and u==q.j and len(h)>2 and (p,h[1][1]) in self.gam:
                k=h[1][1]
                return z+word((q.h,)*bool(q.h))+poly(h[1:],q.tail,self.gam[p,k])
            b=min(t for t in (q.h,q.j,d,q.r)if t>=u)
            return z+poly(h,(b,))
        return self.inactive[x,p]+poly(h,(d,))

    def features(self):
        a=self.a
        d=self.d
        self.ps=[cn.summary(c)for c in a]
        self.last=[h[:len(self.head)]==self.head for h in self.ps]
        self.gam={}
        self.high={}
        self.inactive={}
        for x,c in enumerate(a):
            prev=word(self.head)+((o.token,)if not d else ())
            n=0
            for p,h in enumerate(c):
                if not self.last[p]:continue
                high=h==one(p,d+1)
                if high:
                    q=self.types[p]
                    quota=[]
                    for g in range(p+1,x):
                        if (p,g)not in self.gam:continue
                        if not q.tail or c[g]<channel(p,q.j,g,0):continue
                        k=c[g][-2][2]
                        assert c[g]==channel(p,q.j,g,k)
                        while quota and quota[-1]<k:quota.pop()
                        quota.append(k)
                    if q.tail:assert tuple(quota)<q.tail
                    self.gam[p,x]=tuple(quota)
                alive=high or p in self.types and any(c[g] and a[g][p]==one(p,d+1) for g in range(p+1,x))
                self.high[p,x]=alive
                self.inactive[x,p]=prev+((d,()),)*n
                if alive and h and h[0][1]==p:
                    prev=word(self.head)+(o.named(self.pos[p],d),)
                    n=0
                if h==one(p,d):
                    n+=1
                    if alive and self.types[p].high(d):n+=self.types[p].tail.count(d)

    def check(self):
        assert len(self.a)==len(self.pos)
        assert not self.pos or self.pos[-1]+1==len(self.f)
        assert all(x<y for x,y in zip(self.pos,self.pos[1:]))
        self.features()
        rows=[]
        for x,c in enumerate(self.f):
            assert not c or c[0][1]!=B
            q=[]
            s=()
            for p,h in c:
                s=o.add(s,gr.key(h,x))
                q.append((p,s))
            rows.append(q)
        for x,c in enumerate(self.a):
            for p,h in enumerate(c):
                if not h:continue
                W=self.price(h,x)
                z=self.pos[x]
                while z>self.pos[p]:
                    z=next((p for p,v in rows[z]if v>=W),-1)
                assert z==self.pos[p],(x,p,h,W,z,self.pos[:50],self.types,o.disp(self.f[:12])[:460])
        return self

    def move(self,n,cert=False):
        self.check()
        x=len(self.a)-1
        c=raw.w.bad_root(self.a[x])
        v=raw.step(self.a,n)
        older={k:q for k,q in self.types.items()if k<x}
        if c<0 or not n:
            pos=self.pos[:-1]
            return Cover(self.d,v,self.f[:pos[-1]+1]if pos else (),pos,older,self.head)
        g=self.pos[c]
        w=self.pos[-1]-g
        fpos=self.pos[:-1]+tuple(p+i*w for i in range(1,n+1)for p in self.pos[c:-1])
        roles={**older,**{k+i*(x-c):q for i in range(1,n+1) for k,q in older.items() if k>=c}}
        z=Cover(self.d,v,(),fpos,roles,self.head)
        z.features()
        W=()
        for i in range(n):
            r=c+i*(x-c)
            y=r+(x-c)
            val=max(z.price(h,y) for h in v[y][r:y])
            val=tuple((t,gr._move(b,lambda p:(0,p[1]-i*w) if not p[0]and p[1]>=g+i*w else p))for t,b in val)
            W=max(W,val)
        assert W<self.price(self.a[x][c],x),(W,c,self.types,self.a[x],self.price(self.a[x][c],x),n)
        f=write(self.f,g,W,n,cert)
        z.f=f[:fpos[-1]+1]
        return z

def samples(d,number,width,seed):
    rng=Random(seed)
    def elem():
        h=rng.randrange(d+1)
        k=rng.randrange(width+1)
        tail=tuple(sorted((rng.randrange(h+1)for _ in range(k)),reverse=True))
        r=rng.randrange(h,d+1)
        return Block(h,tail,r)
    for _ in range(number):
        n=rng.randrange(1,4)
        blocks=tuple(sorted((elem()for _ in range(n)),reverse=True))
        if rng.randrange(2) and (len(blocks)==1 or blocks[-1]<blocks[-2]):
            yield Series(d,blocks[:-1],blocks[-1])
        else:yield Series(d,blocks)


def trials(d=2,number=120,width=3,seed=863):
    rng=Random(seed)
    st=Counter()
    for v in samples(d,number,width,seed):
        for n in (0,1,2):
            trace=[]
            try:
                s=start(v,n,cert=not st['seeds']%14 and width<=3 and n<2)
                s.check()
                st["seeds"]+=1
                st["width"]=max(st["width"],len(s.f))
                for i in range(47):
                    if not s.a:break
                    u=0 if len(s.a)>21 or len(s.f)>350 else rng.choice((0,0,1,1,1,2))
                    trace.append(u)
                    s=s.move(u,cert=not st["moves"]%131 and len(s.f)<50)
                    st["moves"]+=1
                    if u:st['positive']+=1
                s.check()
            except Exception:
                print("failure",v,n,trace,flush=True)
                raise
    return dict(st)

if __name__=='__main__':
    import sys
    print(trials(*map(int,sys.argv[1:])))
