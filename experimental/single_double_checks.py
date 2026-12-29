from collections import Counter
from random import Random
from dataclasses import dataclass
from experimental.fork_rows_cover import write,o,cn,word
from experimental.fork_price_checks import poly
from full import weak_y as w, grades as gr
from full import raw_steps as raw
from low.native_bt import _word,_prefix,bt_step
try:
    from experimental.single_double import OpenFork,points,one,two,bare
except ModuleNotFoundError:
    from single_double import OpenFork,points,one,two,bare


@dataclass
class Stage:
    v:OpenFork
    a:tuple
    f:tuple
    prem:dict

    @classmethod
    def start(cls,v,n):
        a=raw.step(v.table(),n)
        return cls(v,a,v.code(n),{(3*i,3*i+2):3*i+1 for i in range(n+1)})

    def price(self,h):
        if not h:return ()
        v=self.v
        p,b=h[0][1:]
        u=(o.named(p,v.d),)
        if b==0:return u
        if b==v.d+1:
            assert len(h)==2
            return u+word((v.d,0))
        if b==v.h+1 and len(h)>2:
            t,k=h[1][1:]
            root=self.prem.get((p,t))
            if root is None:
                return u+(o.named(t,v.h),)+(poly(h[1:],v.h)if v.h else ())
            assert k<=v.k
            return u+(o.named(root,v.h),)+word((v.h,)*bool(v.h))+poly(h[1:],v.k)
        q=min(s for s in (v.h,v.h+1,v.t,v.r,v.d)if s>=b)
        return u+poly(h,q)

    def check(self,count):
        v=self.v
        for (p,u),a in self.prem.items():
            q=one(p,v.h+1)
            assert p<a<u and self.a[u][a]>=q
            assert self.a[u][p]==self.a[a][p]==one(p,v.d+1)
            for b in range(a+1,u):
                if self.a[u][b]>=two(v.h,p,b,0):
                    assert self.prem.get((p,b))==a,(v,self.prem,p,a,u,b)
                    assert self.a[u][b]<two(v.h,p,b,v.k)
                    count['early']+=1
            for x in range(u+1,len(self.a)):
                assert self.a[x][u]<=two(v.h,p,u,v.k)
                if self.a[x][u]>=two(v.h,p,u,0):
                    for b in range(a+1,u):
                        if self.a[x][b]>=two(v.h,p,b,0):
                            assert self.prem.get((p,b))==a,(v,self.prem,p,a,u,b,x)
                            assert self.a[x][b]<two(v.h,p,b,v.k)
                            count['live']+=1
        cost=[]
        for x,col in enumerate(self.f):
            assert not col or col[0][1]!=bare
            acc=()
            row=[]
            for g,h in col:
                acc=o.add(acc,gr.key(h,x))
                row.append((g,acc))
            cost.append(row)
            for i,u in enumerate(self.a[x]):
                if not u:continue
                count['prices']+=1
                q=self.price(u)
                j=x
                while j>i:j=next((p for p,t in cost[j]if t>=q),-1)
                assert j==i,(v,x,u,i,j,q,o.disp(self.f[:9]))

    def descend(self,n,cert,count):
        v=self.v
        a=self.a
        f=self.f
        x=len(a)-1
        c=w.bad_root(a[-1])
        b=raw.step(a,n)
        prem={(p,j):t for (p,j),t in self.prem.items() if j<x}
        if c<0 or n==0:return Stage(v,b,f[:-1],prem)
        for i in range(1,n+1):
            move=lambda q:q+i*(x-c)if q>=c else q
            for (p,j),t in self.prem.items():
                if c<=j<x:prem[move(p),move(j)]=move(t)
        W=max(self.price(h) for h in b[x][c:])
        assert W<self.price(a[x][c]),(v,x,c,W,self.price(a[x][c]))
        return Stage(v,b,write(f,c,W,n,cert),prem)


def tests(D=3,runs=10,seed=978):
    rng=Random(seed)
    out=Counter()
    for v in points(D):
        out['points']+=1
        for n in range(1,5):
            out['seed']+=1
            for rep in range(runs):
                s=Stage.start(v,n)
                trace=[]
                for j in range(40):
                    if not s.a:break
                    try:s.check(out)
                    except Exception:print(v,n,trace);raise
                    c=0 if len(s.a)>22 else rng.choice((0,0,0,1,1,2))
                    trace.append(c)
                    try:s=s.descend(c,not rep and not n%2 and j<6,out)
                    except Exception:print(v,n,trace);raise
                    out['steps']+=1
    print(out)


def compare_prices(D=3,runs=10,seed=387):
    rng=Random(seed)
    out=Counter()
    for v in points(D):
        for n in range(1,4):
            for rep in range(runs):
                s=Stage.start(v,n)
                trace=[]
                for j in range(25):
                    if len(s.a)<4:break
                    y=w.decode(s.a,check=False)
                    rows=w.rows(y,check=False)
                    prices=[]
                    for z,row in enumerate(rows):
                        vv=[s.price(h)for h,_ in row]
                        out['rows']+=len(vv)
                        for u,(l,r)in enumerate(zip(vv,vv[1:])):
                            if l>=r:
                                print(v,n,trace,s.prem,z,w.pairs(row[u][0]),w.pairs(row[u+1][0]),l,r)
                                raise AssertionError
                        prices.append(dict(zip([h for h,_ in row],vv)))
                    t=0 if len(s.a)>16 else rng.choice((0,0,1,1,2))
                    trace.append(t)
                    snap=s.descend(t,False,out)
                    if t and len(snap.a)>=len(s.a):
                        root=w.bad_root(s.a[-1])
                        for i in range(1,t+1):
                            delta=i*(len(s.a)-1-root)
                            move=lambda q:q+delta if q>=root else q
                            for x in range(root,len(s.a)-1):
                                for char,value in prices[x].items():
                                    mv=tuple((d,gr._move(word,lambda q:q if q[0] else(0,move(q[1]))))for d,word in value)
                                    assert snap.price(w.moved(char,root,delta))==mv
                                    out['copy']+=1
                    s=snap
    print(out)


def physical(v,n,f,stat,stack=()):
    stack=list(stack)
    start=len(stack)
    d,h,k=v.d,v.h,v.k
    for idx,c in enumerate(f):
        x=idx+start
        end=next((u for u in range(idx+1,len(f))if not f[u]or f[u][0][0]<x),len(f))
        body=f[idx+1:end]
        l=0
        while True:
            z=v.rows(x+l*3)
            if body[3*l:3*l+3]!=z[:-1]+(z[-1][:-1],):break
            l+=1
        assert l<=n
        assert body<=gr._move(v.code(n)[1:],lambda u:u+x)
        stack.append([None,None,l])
        W=()
        stat['positions']+=1
        for i,(p,r)in enumerate(c):
            W=o.add(W,gr.key(r,x))
            C=(o.named(p,d),(d,()),bare)
            assert W<=C
            stat['slots']+=1
            if W==C:
                assert i+1==len(c)
                stack[x][0]=p
                stat['sat']+=1
            if stack[p][0] is not None:
                q=stack[p][0]
                E1=(o.named(q,d),(v.t,()))
                assert W<=E1
                if W==E1:
                    target=(((q,(d,())),)if v.t<d else ())+((q,bare),)
                    assert c[i+1:]<=target
                    if c[i+1:]==target:
                        stack[x][1]=(q,p)
                        stat['pair']+=1
            if stack[p][1] is not None:
                q,g=stack[p][1]
                E2=(o.named(q,d),o.named(g,h))+word((h,)*int(h>0)+(k,))
                assert W<=E2
                if W==E2:
                    target=((g,(v.t,())),)+(((q,(v.r,())),)if v.r>v.t else ())
                    assert c[i+1:]<=target
                    stat['pay']+=1
                    if c[0][0]!=p:stat['via']+=1
                    if c[i+1:]==target:
                        assert l<stack[q][2]
                        stat['drop']+=1
            if r[1]:
                physical(v,n,r[1],stat,stack)


def histories(D=3,runs=3,seed=142):
    rng=Random(seed)
    stat=Counter()
    for v in points(D):
        for n in range(4):
            for _ in range(runs):
                b=gr.decode(v.code(n))
                for j in range(39):
                    if not b:break
                    physical(v,n,gr.encode(b,check=False),stat)
                    b=bt_step(b,rng.choice([0,0,1,1,2,3]))
                    stat['tables']+=1
                    size=len(tuple(_word(b)))
                    if size>900:break
                    if size>160 or size>7 and rng.random()<.09:
                        b=_prefix(b,rng.randint(1,size-1))
    return dict(stat)


def transport(D=4):
    stat=Counter()
    for v in points(D):
        p,g,t=3,4,5
        right=tuple(range(6,(8+v.h)*3+1,3))
        a=raw.step(v.table(),8+v.h)[:right[-1]+1]
        q=right[0]
        # 先把一个任意晚第二号的普通模式移入早定义址。
        low=two(v.h,p,q,v.h)
        assert raw.Lookup(a).available(q,low) and a[-1][q]>=low
        a,rs,f=raw.insert(a,right,g,one(p,v.t))
        g,t=f(g),f(t)
        assert q<g and a[g][q]>=low
        assert a[t][g]==one(p,v.t)
        # 固定名点，及它以后的非空延长。
        mid=two(v.h,p,g,v.h)
        top=two(v.h,p,t,v.k)
        evidence=[(q,low)]
        if v.h:
            v0=mid
            for i in range(v.h):
                v0=w.extend(v0,rs[i],v.h-1-i)
                evidence.append((rs[i],v0))
        if not v.k:
            evidence.append((rs[-3],mid))
            stat['static']+=1
        else:
            r=top
            for i in range(v.k):
                r=w.extend(r,rs[i],v.k-1-i)
                evidence.append((rs[i],r))
            stat['dynamic']+=1
        l=raw.Lookup(a)
        assert all(e<top and l.available(q,e) and a[-1][q]>=e for q,e in evidence)
        b,rt,h=raw.insert(a,rs,t,top)
        c,ru,j=raw.insert(b,rt,p,one(p,v.d+1),h(t))
        root=j(h(p))
        for x in (root,)+ru:
            assert c[x][p]==one(p,v.d)
            assert c[x][g]==one(p,v.t)
            assert c[x][t]
            for q,e in evidence:
                assert c[x][q]>=e
                stat['preserved']+=1
        # 新的特殊定义址仍可把早见证移到它以前。
        d,rv,r=raw.insert(c,ru,g,one(p,v.t))
        for x in (r(root),)+rv:
            assert d[x][r(g)]>=one(p,v.t)
            assert d[x][p]>=one(p,v.d)
        stat['scripts']+=1
        stat['width']=max(stat['width'],len(d))
    return dict(stat)


if __name__=='__main__':
    print(transport(4))
    print(histories(3,5))
    tests(3,10)
    compare_prices(3,2)
