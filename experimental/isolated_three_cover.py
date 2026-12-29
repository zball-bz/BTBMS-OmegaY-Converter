"""高标叶穿过同根分叉以后才释放。实际取支、覆盖及复算。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from low.native_bt import reachable
from full.embedding import bt_standard
from . import isolated_three as it
from . import isolated_relay as ir
from . import m_open as op
from .fork_rows_cover import write,word
from .three import parameters
from . import cnf_upper as cn

def one(p,k):return w.extend((),p,k)

def start(z,n,cert=False):
    v=z.local
    d=v.d
    i,j,k=parameters(v.a,v.b)
    plus=i>j-1+int(j==k)
    m=len(z.levels)
    H=j==d+1 and (plus or k>0)
    a=raw.step(w.encode(z.y()),n)
    f=z.form()
    if plus and H:
        f=gr.step(f,2*n+1)
    elif plus or not k:
        f=gr.step(f,n)
    else:
        f=gr.step(f,n+6)
        f=gr.step(f[:-1]+(f[-1][:-1]+((f[-1][-1][0],gr.BARE),),),n+int(H))
    pos=[]
    result=[]
    if H:
        reps=(2*n+2) if plus else n+2
        for t in range(reps):
            p=t*(m+1)
            pos.append(p)
            result.append(())
            if t==0 or plus and not t%2:
                pos.extend(range(p+1,p+m+1))
                result.extend(z.levels)
    else:
        pos=list(range(len(a)))
        result=([(),*z.levels,()]*(n+1) if plus else [(),*z.levels]+[()]*(n+1))
    f=f[:pos[-1]+1]
    if cert:assert reachable(z.bt(),gr.decode(f))
    return Cover(z,n,a,f,tuple(pos),tuple(result))


@dataclass
class Cover:
    z:it.Isolated
    n:int
    a:tuple
    f:tuple
    pos:tuple
    state:tuple

    def price(self,h):
        if not h:return ()
        p,u=h[0][1:]
        def poly(t,b):
            val=cn.price(t,((),)*(t[0][1]+1),(b,))
            return tuple((e//2,())if not e%2 else op.named(self.pos[r],e//2)for e,r in val)
        mark=self.state[p]
        if mark:
            e,length=mark
            return word((e,)*length)+poly(h,e)
        if isinstance(self.z,ir.Rows):
            d=self.z.d
            head=(op.named(self.pos[p],d),)
            if u<=d:return head+(poly(h,d) if d else ())
            top=one(p,d+1)
            assert h[0]==top[0]
            head+=word((d,)*int(bool(d)))
            lim=self.z.inner
            if len(h)==2:return head+word(lim)
            g=h[1][1]
            paid=[]
            for z in range(p+1,g):
                if self.a[z][p]!=top:continue
                q=self.a[g][z]
                if q<w.extend(top,z,0):continue
                k=w.degree(q)
                assert q==w.extend(top,z,k)
                while paid and paid[-1]<k:paid.pop()
                paid.append(k)
            assert tuple(paid)<lim
            B=cn.price(h[1:],(tuple(paid),)*(g+1),lim)
            return head+tuple((e//2,()) if not e%2 else op.named(self.pos[a],e//2)for e,a in B)
        v=self.z.local
        d=v.d
        i,j,k=parameters(v.a,v.b)
        plus=i>j-1+int(j==k)
        H=j==d+1 and (plus or k>0)
        v=(op.named(self.pos[p],d),)
        if not u:return v
        x=v+word((d,)*bool(d))
        if u==d+1 and len(h)==2:
            if H:return x+word((k,) if plus else (k-1,)*(self.n+3))
            return x+(gr.BARE,)
        if u==j and len(h)>2 and (k<j or not plus):
            g=h[1][1]
            if self.a[g][p]==one(p,d+1):
                top=k-int(not plus)
                assert top>=0
                t=sum(self.a[s][p]==one(p,d+1)and self.a[g][s]==w.extend(one(p,j),s,top)
                       for s in range(p+1,g))
                assert t<=self.n and (not plus or not t)
                return v+word(((j-1,)*(j>1))+(top,)*t)+poly(h[1:],top)
        return v+poly(h,min(s for s in (j-1,j,d,i-1) if s>=u))

    def check(self,cnt):
        assert len(self.state)==len(self.a)==len(self.pos)
        assert not self.f or len(self.f)==self.pos[-1]+1
        nodes=[]
        for x,c in enumerate(self.f):
            if c:assert c[0][1]!=gr.BARE
            z=()
            bills=[]
            for p,h in c:
                z=op.add(z,gr.key(h,x))
                bills.append((p,z))
            nodes.append(bills)
        for x,c in enumerate(self.a):
            mark=self.state[x]
            q=w.bad_root(c) if isinstance(mark,int) else -1
            pos=self.pos[x]
            if q>=0:
                assert c==self.a[q]+(one(q,mark),)+((),)*(x-q-1)
                assert self.f[pos]==((self.pos[q],it.letter(pos,mark)),)
                assert self.pos[q]+x-q==pos
            else:
                prev=()
                for h in sorted(set(c)):
                    if not h:continue
                    s=self.price(h)
                    assert s>prev,(h,s,prev)
                    prev=s
            for t,h in enumerate(c):
                if not h or t==q:continue
                assert not isinstance(self.state[t],int)
                b=self.price(h)
                y=pos
                while y>self.pos[t]:
                    y=next((p for p,u in nodes[y]if u>=b),-1)
                    cnt['links']+=1
                assert y==self.pos[t],(x,t,w.pairs(h),b,y,self)
                cnt['edges']+=1

    def move(self,n,cnt,cert=False):
        c=w.bad_root(self.a[-1])
        a=raw.step(self.a,n)
        x=len(self.a)-1
        pos=self.pos
        s=self.state
        f=self.f
        if c<0 or not n:
            pos=pos[:-1]
            f=f[:pos[-1]+1] if pos else ()
            s=s[:-1]
            cnt['delete']+=1
        else:
            p=pos[c]
            dx=pos[-1]-p
            if type(s[-1])is int:
                e=s[-1]-1
                k=max((t[1]+1 for t in s[:c] if isinstance(t,tuple) and t),default=0)
                base=gr.step(f,k+n)
                cap=base[:-1]+(base[-1][:-1]+((p,gr.BARE),),)
                f=gr.step(cap,n)
                if cert:assert reachable(gr.decode(self.f),gr.decode(f))
                s=s[:c]+tuple(t for j in range(n+1)for t in ((e,k+j),)+s[c+1:-1])
                cnt['release']+=1
            else:
                W=max(self.price(h)for h in a[x][c:])
                assert W<self.price(self.a[x][c])
                f=write(f,p,W,n,cert)
                s=s[:-1]+s[c:-1]*n
                cnt['regular']+=1
            pos=pos[:-1]+tuple(t+j*dx for j in range(1,n+1)for t in pos[c:-1])
            f=f[:pos[-1]+1]
        assert f<self.f
        cnt['steps']+=1
        return Cover(self.z,self.n,a,f,pos,s)

def run(D=4,R=2,S=38,seed=28103):
    rng=Random(seed)
    stat=Counter()
    for z in it.terms(D,R):
        assert it.Isolated.from_form(z.form())==it.Isolated.read(False,z.y())==z
        assert w.standard(z.y()) and bt_standard(z.bt())
        stat['terms']+=1
        for n in range(5):
            h=start(z,n,True)
            h.check(stat)
            stat['initial']+=1
            for trial in range(2):
                q=h
                for step in range(S):
                    if not q.f:break
                    r=0 if len(q.f)>=33 else rng.choice((0,0,1,1,2))
                    if trial and step==0:r=0
                    try:
                        q=q.move(r,stat,trial==1 and step%6==1)
                        q.check(stat)
                    except:
                        print('failure',z,n,trial,step,r,flush=True)
                        raise
    print(stat,flush=True)

if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

