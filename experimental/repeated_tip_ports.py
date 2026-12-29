"""多次重新取得早地址。真实 Y 访问脚本。"""
from __future__ import annotations
from collections import Counter
from experimental.repeated_tip import Repeat,After,w,gr,one
from experimental.fork_series_cover import Cover,Block
from full import raw_steps as rw
from full.embedding import bt_standard
from random import Random

def arm(a,p,g,n,d):
    assert a[g][:p+1]==a[p]+(one(p,d+1),)
    assert max(a[g][p+1:],default=())<one(p,0)
    for k in range(n):
        assert a[g+k+1]==a[p]+(one(p,0),)+a[g][p+1:]+(one(p,0),)+((),)*k

def initialize(q,S,K):
    a=rw.step(q.table(),S)
    a=rw.step(a[:-q.r],K)
    size=S*(1+q.r)+1
    p=K*size
    assert p+size==len(a)
    return a,p,S

def light(a,p,g,r,d,mu,K=3):
    arm(a,p,g,r,d)
    assert max(a[p])>=mu
    a=rw.step(a[:g+r+1],1)
    b=g+r
    assert a[b][g]==max(a[p])and a[b][p]==one(p,d+1)
    a=rw.step(a[:b+1],K)
    dx=b-p
    for j in range(K):
        z=p+j*dx
        h=g+j*dx
        arm(a,z,h,r-1,d)
        assert a[z+dx][z]==one(z,d)
        assert a[z+dx][h]>=mu
    return a,dx

def widen(a,p,g,r,d,mu,dx):
    # 保留二份右材料，原位留下比 μ 更晚的 F。
    h=one(p,d+1)
    b=p+3*dx
    assert a[b][g]>=mu
    a=rw.cap(a[:b+1],p,h,1,g)
    z=p
    p=b
    g+=3*dx
    arm(a,p,g,r,d)
    assert a[p][z]==one(z,d)
    assert a[p+dx][g]>=mu
    return a,p,g,z


def renewal(a,p,g,r,d,mu,dx,stats):
    assert r>=1
    a,p,g,z=widen(a,p,g,r,d,mu,dx)
    b=p+dx
    before=a
    a=rw.cap(a[:b+1],g,mu,1)
    arm(a,p,b,r,d)
    assert a[b][:g]==before[g]
    # 第一个缝处旧 g 还在底链上。保存原定义名和此次要问的早资料。
    assert a[b][g] and a[b][g]<mu
    assert a[b][p]==one(p,d+1)
    for i in range(g,b):
        val=before[b][i]
        if val<mu:assert a[b][i]==val
        stats['preserved']+=1
    higher=one(z,d)
    assert higher>mu
    a,dx=light(a,p,b,r,d,higher)
    assert a[p+dx][p]==one(p,d)
    assert a[p+dx][b]>=higher
    stats['renew']+=1
    return a,p,b,higher,dx

def ports(d,r,S,st,K=4):
    q=Repeat(d,r)
    a,x,s=initialize(q,S,K)
    for j in range(S):
        mu=max(a[x])
        g=x+1+(s-1)*(1+r)
        a,dx=light(a,x,g,r,d,mu)
        st['phase']+=1
        for i in range(r-1,0,-1):
            a,x,g,mu,dx=renewal(a,x,g,i,d,mu,dx,st)
        t=x+2*dx
        s-=1
        a=a[:t+1+s*(r+1)]
        assert max(a[t])>mu
        for i in range(s):arm(a,t,t+1+i*(r+1),r,d)
        x=t
        st['retained']+=s
    st['max']=max(st['max'],len(a))
    return a


def run(d,N=90,seed=514):
    stat=Counter()
    for r in range(1,6):
        for s in (1,2,3):
            ports(d,r,s,stat)
    rng=Random(seed+d)
    for _ in range(N):
        q=Repeat(d,rng.randint(1,5))
        assert w.standard(q.y())and bt_standard(q.bt())
        assert q.table()==w.encode(q.y())
        assert q==Repeat.read_form(q.form())==Repeat.read_table(q.table())
        after=After(d)
        assert raw_y(after,q.r)==q.table()
        assert gr.step(after.form(),q.r-1)<q.form()<gr.step(after.form(),q.r)
        for n in range(4):
            f=q.code(n)
            a=w.encode(q.raw(n))
            assert gr.step(q.form(),n)==f
            assert raw_y(q,n)==a
            t=Cover(d,a,f,tuple(range(len(a))),{0:Block(0,(),0)})
            for j in range(39):
                if not t.a:break
                u=rng.choice((0,0,0,1,1,1,2)) if len(t.a)<22 and len(t.f)<140 else 0
                t=t.move(u,cert=not stat['moves']%175 and len(t.f)<40)
                stat['moves']+=1
                stat['positive']+=int(u>0)
            t.check()
    print(d,stat)

def raw_y(t,n):return rw.step(t.table(),n)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

