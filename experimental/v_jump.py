"""V_d 的有标记跳跃树。rank_path 只算给出的有限路径的必要名次。"""
from dataclasses import dataclass

from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable, _prefix, _word
from experimental import cnf_upper as cn, dormant as dm, ledge_ceiling as lc, ledge_alias as la


def _users(c,x):
    return [p for p,h in enumerate(c.a[x]) if h and h[0][1]==p and c.slots[x][p][0]==p and h[0][2]<=c.d]


def inequalities(c):
    for x,row in enumerate(c.a):
        first=_users(c,x)
        for p,q in zip(first,first[1:]):
            fee=any(h and h[0][1:]==(j,c.d) for j,h in enumerate(row[p:q],p))
            yield p,q,int(fee)


def close(y,d,lower=None):
    c=lc.Chart.read(y,d)
    v=list(lower or (0,)*len(y))
    for p,q,k in sorted(set(inequalities(c))):
        v[q]=max(v[q],v[p]+k)
    return tuple(v)


def origin(y,n):
    x=len(y)-1
    if n==0 or y[-1]==1:return tuple(range(x))
    a=wy.bad_root(wy.encode(y,check=False)[-1])
    return tuple(range(x))+tuple(range(a,x))*n


def previous(y,d,n,future):
    lower=[0]*len(y)
    back=origin(y,n)
    assert len(back)==len(future)
    for p,v in zip(back,future):lower[p]=max(lower[p],v)
    return close(y,d,lower)


def path(y,ns):
    out=[y]
    for n in ns:
        if not out[-1]:raise ValueError("空终点")
        out.append(wy.step(out[-1],n,check=False))
    return out


def rank_path(ys,d,ns):
    ranks=[close(ys[-1],d)]
    for n,y in reversed(list(zip(ns,ys))):
        ranks.append(previous(y,d,n,ranks[-1]))
    return ranks[::-1]


def _L(d):return (2*d,0)
def _J(d,v):return (2*d+1,v)


def letter(x,d,u):
    if u[0]==2*d+1:return dm._L(x,d)+dm.I(x)*(u[1]+1)
    return dm._letter(x,u)


def column(x,d,c):
    vals=[]
    out=[]
    for p,h in c:
        if h[:d]==dm._L(x,d) and len(h)>d:
            assert h[d:]==dm.I(x)*(len(h)-d)
            v=_J(d,len(h)-d-1)
        else:v=dm._column(((p,h),),x,d)[0][0][0]
        while vals and vals[-1]<v:vals.pop()
        vals.append(v)
        out.append((tuple(vals),p))
    return tuple(out)


@dataclass
class Table:
    c:lc.Chart
    rank:tuple
    high:int

    @classmethod
    def read(cls,y,d,rank,high):
        c=lc.Chart.read(y,d)
        assert all(rank[q]>=rank[p]+k for p,q,k in inequalities(c))
        assert all(t<high for t in rank)
        return cls(c,rank,high)

    def price(self,x,h):
        if not h:return ()
        d=self.c.d
        p,k=h[0][1:]
        if k==d+1:return (_J(d,self.high),)
        a,t=self.c.slots[x][p]
        pre=(_J(d,self.rank[a]),) if a>=0 else ()
        return pre+(_L(d),)*t+cn.price(h,((),)*(p+1),(d,))

    def covers(self,b):
        if len(self.c.a)!=len(b):return False
        paths=[column(j,self.c.d,c) for j,c in enumerate(b)]
        for x,c in enumerate(self.c.a):
            if b[x] and not b[x][0][1]:return False
            for i,h in enumerate(c):
                if not h:continue
                e=self.price(x,h)
                t=x
                while t>i:t=next((p for v,p in paths[t] if v>=e),-1)
                if t!=i:return False
        return True

    def pay(self,y,n):
        x=len(y)-1
        assert n>0 and x>0
        _,s,a=wy.cut(y,check=False)
        if x not in self.c.high:return max(self.price(x,h) for h in s[a:])
        d=self.c.d
        z,t=self.c.slots[x][a-1]
        if a and self.c.a[a][a-1]==wy.extend((),a-1,d):t+=1
        return ((_J(d,self.rank[z]),) if z>=0 else ())+(_L(d),)*(n+t)


def initial(y,d,rank):
    top=max(rank)+1
    b=((),)+tuple(((i-1,letter(i,d,_J(d,top))),)for i in range(1,len(y)))
    return top,b


def _cover_step(y,b,d,n,state,*,check=True):
    if y[-1]==1 or n==0:return b[:-1]
    x=len(y)-1
    a=wy.bad_root(state.c.a[x])
    ticket=state.pay(y,n)
    assert ticket<state.price(x,state.c.a[x][a])
    paths=column(x,d,b[x])
    j,p=next((j,q)for j,(s,q)in enumerate(paths)if s>ticket)
    pre=paths[j-1][0] if j else ()
    k=0
    while k<min(len(ticket),len(pre)) and ticket[k]==pre[k]:k+=1
    c=b[x][:j]+tuple((p,letter(x,d,u))for u in ticket[k:])+((p,()),)
    u=b[:-1]+(c,)
    if check:assert reachable(b,u),(y,b,ticket,c)
    length=len(tuple(_word(u)))
    while p>a:
        u=_prefix(bt_step(u,1),length)
        p=u[-1][-1][0]
    assert p==a
    return bt_step(u,n)


def run(y,d,ns,*,check=True):
    ys=path(y,ns)
    rs=rank_path(ys,d,ns)
    top,b=initial(y,d,rs[0])
    assert Table.read(y,d,rs[0],top).covers(b)
    if check:assert bt_standard(b)
    for k,n in enumerate(ns):
        old=Table.read(ys[k],d,rs[k],top)
        new=Table.read(ys[k+1],d,rs[k+1],top)
        c=_cover_step(ys[k],b,d,n,old,check=check)
        assert c<b and new.covers(c),(ys[k],b,n,ys[k+1],c)
        if check:assert bt_standard(c)
        b=c
    return rs,b


def sample(d,N=300):
    from random import Random
    rng=Random(8700+d);steps=moves=seen=0
    for i in range(N):
        v=wy.step(la.raw(d),rng.randrange(1,5),check=False)
        y=v;ns=[]
        for _ in range(16):
            if not y or len(y)>21 or max(y)>10**9:break
            n=rng.randrange(4)
            if rng.random()<.25:n=0
            ns.append(n);y=wy.step(y,n,check=False)
        r,b=run(v,d,ns)
        steps+=len(ns)
        moves+=sum(max(z,default=0)>0 for z in r)
        seen=max(seen,max(r[0],default=0))
    return steps,moves,seen


def ladder(d,k,*,expand=False):
    """产生 k-1 次正跳。expand=True 时把所有降末和截词展成原始单步。"""
    if k<2:raise ValueError("重复数至少 2")
    v=wy.step(la.raw(d),1,check=False)
    ns=[0,k]
    y=wy.step(v[:-1],k,check=False)
    width=len(y)
    assert width==2*k+3
    left=1+2*(k-1)
    w=origin(v[:-1],k)
    assert w[left]==1
    for j in range(k-1,0,-1):
        u=y[2*j+2]
        if expand:
            while y[-1]>u:
                t=wy.step(y,1,check=False)
                ns.extend([1]+[0]*(len(t)-width))
                y=t[:width]
        else:
            assert y[-1]>=u
            y=y[:-1]+(u,)
        a=2*j+1
        assert left==a and wy.bad_root(wy.encode(y,check=False)[-1])==a
        u=wy.step(y,1,check=False)
        assert (a-2,width-1,1) in inequalities(lc.Chart.read(u,d))
        assert origin(y,1)[width-1]==left
        left=a-2
        y=u[:width]
        if expand:ns.extend([1]+[0]*(len(u)-width))
    if expand:
        rs,b=run(v,d,ns)
        assert rs[0][1]>=k-1
        return len(ns),rs[0][1]
    return k-1


if __name__=='__main__':
    for d in (1,2,3):print(d,sample(d),flush=True)
    print([ladder(d,20) for d in (1,2,3)])
    print(ladder(1,3,expand=True))
