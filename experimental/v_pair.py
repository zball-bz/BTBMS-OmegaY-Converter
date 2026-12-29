"""活跃双裸入口中，把最高标的次数 d+1 和普通授权的次数 k 分开。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full import weak_y as w
from full.normal_y import normalize
from full.embedding import bt_standard
from low.native_bt import _word, _prefix, bt_step
from experimental import ledge_ceiling as lc, dormant as dm, cnf_upper as cn
from experimental.strong_anchors import K
from experimental.ledge_v_port import _run, _lower, _match, _fire, _shift


def _degree(d,k):
    if type(d)!=int or type(k)!=int or not 1<=k<=d:
        raise ValueError("需要 1≤k≤d")


def raw(d,k):
    _degree(d,k)
    return (1,2,d+5,d+8+k)


def point(d,k):
    _degree(d,k)
    return (1,d+3,d+4,2,d+5,d+8+k)


def cost(d,k,x,p):
    return (p,K(x,x)*d+K(x,p)),(p,K(x,x)*k)


def bound(d,k):
    _degree(d,k)
    return ((),cost(d,k,1,0)+((0,()),))


def tower(d,k,n):
    _degree(d,k)
    if type(n)!=int or n<0:raise ValueError("份数应为自然数")
    return ((),)+tuple(cost(d,k,x,x-1)for x in range(1,n+1))


def translate(bt,x):
    if bt:
        if len(x)!=2 or x[0] or len(x[1])!=3:raise ValueError("只处理三笔的单列")
        d,k=len(x[1][0][1])-1,len(x[1][1][1])
    else:
        if len(x)!=6:raise ValueError("只处理六位词")
        d=x[1]-3;k=x[5]-d-8
    if (bound if bt else point)(d,k)!=x:raise ValueError("不在双参数族中")
    return (point if bt else bound)(d,k)


class Chart(lc.Chart):
    @classmethod
    def make(cls,y,d,k):
        t=super().read(y,d)
        t.k=k
        return t

    def price(self,x,h):
        if not h:return ()
        p,r=h[0][1:]
        d=self.d
        if r==d+1:
            assert self.high[x]==p
            return ((2*d+1,p),)
        b,t=self.slots[x][p]
        pre=() if b<0 else ((2*d+1,b),)
        limit=self.k if b==p else d
        if r>limit:raise ArithmeticError("有保护的实地址超出 k")
        return pre+((2*d,0),)*t+cn.price(h,((),)*(p+1),(limit,))


def descend(y,b,d,k,n,*,check=True):
    c=Chart.make(y,d,k)
    if check:assert c.covers(b) and bt_standard(b)
    if y[-1]==1 or n==0:return y[:-1],b[:-1]
    x=len(y)-1
    z=w.step(y,n,check=False)
    a=w.bad_root(c.a[x])
    new=Chart.make(z,d,k)
    ticket=max(new.price(x,h)for h in new.a[x][a:])
    if x in c.high:ticket+=((2*d,0),)*(n-1)
    assert ticket<c.price(x,c.a[x][a])
    t=bt_step(dm._ordinary(b,a,ticket,d,check),n)
    assert new.covers(t) and t<b
    if check:assert bt_standard(t)
    return z,t


def upper(maxd=4,N=80):
    rng=Random(178612)
    stats=Counter()
    for d in range(1,maxd+1):
        for k in range(1,d+1):
            b0=bound(d,k)
            assert normalize(raw(d,k))==point(d,k)
            assert translate(True,b0)==point(d,k) and translate(False,point(d,k))==b0
            assert bt_standard(b0)
            for _ in range(N):
                y=w.step(raw(d,k),rng.randrange(1,4),check=False)
                b=tower(d,k,len(y)-1)
                assert b==bt_step(b0,len(y)-1)
                for j in range(14):
                    if len(y)<2 or len(y)>22 or y[-1]>10**7:break
                    if rng.random()<.35:
                        t=rng.randrange(2,len(y)+1)
                        y,b=y[:t],b[:t]
                    if rng.random()<.25:
                        for _ in range(min(y[-1]-1,rng.randrange(1,4))):
                            a,t=descend(y,b,d,k,1)
                            y,b=a[:len(y)],t[:len(y)]
                            stats["lowers"]+=1
                    n=rng.randrange(4)
                    y,b=descend(y,b,d,k,n)
                    stats["moves"]+=1
                    stats["different"]+=d!=k
    return stats


def physical(maxd=4,N=80):
    rng=Random(26491)
    result=Counter()
    def scan(f,st,r,d,k,level=0):
        a=list(st)
        for i,c in enumerate(f):
            x=len(a);m=0
            while i+m+1<len(f) and f[i+m+1]==cost(d,k,x+m+1,x+m):m+=1
            assert m<=r
            closed=not c or len(c)==1 and not c[0][1]
            first=int(bool(c and not c[0][1]))
            old=m if closed else a[c[first][0]][1]
            assert m<=old
            a.append((m,old))
            hs=[]
            for j,(p,h) in enumerate(c):
                hs.append(h)
                L=K(x,x)*k;top=K(x,x)*d+K(x,p)
                assert max(hs)<=top
                result["slots"]+=1
                if top in hs:
                    tail=hs[hs.index(top)+1:]
                    assert all(q<=L for q in tail)
                    if L in tail:
                        assert tail.count(L)==1 and tail[-1]==L and j+1==len(c)
                        assert m<a[p][0]
                        result["full"]+=1
                        result["inner"]+=bool(level)
                        result["mixed"]+=c!=cost(d,k,x,p)
                if h:scan(h,a,r,d,k,level+1)
    for d in range(1,maxd+1):
        for k in range(1,d):
            for i in range(N):
                r=1+i%6;b=tower(d,k,r)
                for _ in range(44):
                    if not b:break
                    result["tables"]+=1
                    scan(b,(),r,d,k)
                    b=bt_step(b,rng.choice([0,0,0,1,1,2,3,4]))
                    size=len(tuple(_word(b)))
                    if size>1080:break
                    if size>185 or (size>6 and rng.random()<.18):
                        b=_prefix(b,rng.randrange(max(2,size//5),size))
    return result


def ports(d,k,gates=2,push=2):
    """先造真正的满 F 槽，再做一次 k 维移低和随后的另一批满 F 槽。"""
    q=5
    m=5
    y=_run(raw(d,k),m)
    a=w.encode(y[:-1],check=False)
    y=y[:-1]+(y[-2]+2,)
    f=tuple(range(len(a)))
    x=len(y)-1
    width=x-w.cut(y,check=False)[2]
    count=push+gates+1
    rail=[x+i*width for i in range(count+1)]
    y=_run(y,count+1)[:rail[-1]+1]
    def prepare(c,u,h):
        nonlocal f,a,y,rail
        _match(a,y,f)
        v=_lower(y,f[c],f[u],_shift(h,f))
        size=rail[-1]-f[c]
        a=_fire(a,c,u,h)
        f=f[:u]+tuple(i+size for i in f[c:])
        rail=[i+size for i in rail[:-1]]
        y=_run(v,1)[:rail[-1]+1]
        _match(a,y,f)
    c=q+2
    for i in range(gates):
        prepare(c+i,c+i+1,w.extend((),c+i,d+1))
    end=len(a)-1
    assert a[end][q]==w.extend((),q,k)
    for i in range(c,c+gates):
        assert a[end][i]==w.extend((),i,d)
    terminal=end
    prepare(q,terminal,w.extend((),q,k))
    old=terminal
    end=terminal+(terminal-q)
    assert a[old][q]==w.extend((),q,k-1)
    keys=[(i,w.extend(w.extend((),q,k),i,k-1))for i in range(c,c+gates)]
    for i in range(push):
        prepare(old,old+1,w.extend((),old,d+1))
        old+=1;end+=1
    for i,h in keys:
        assert a[i][q]==w.extend((),q,k)
        assert a[old][i]>=h and a[end][i]>=h
    for i in range(terminal,old):
        assert a[end][i]==a[old][i]==w.extend((),i,d)
    assert a[end][old]==w.extend((),old,k)
    assert a[old+1][old]==w.extend((),old,d+1)
    return len(y)


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
