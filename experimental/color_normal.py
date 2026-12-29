"""纯静态表的整片弱名改写。见 color_normal.md。"""
from __future__ import annotations
from collections import Counter
from low import static_norm as n
from full import template_weak as tw


def weak(A,j):
    return n.top(A[j])==n.ONE


def packet(A,i):
    """已知是末端单裸时找到这一整片的左右闭端点。"""
    u=v=i
    while u and A[u]==A[u-1]+(n.ZERO,):u-=1
    while v+1<len(A) and A[v+1]==A[v]+(n.ZERO,):v+=1
    return u,v


def support(A):
    """同时检查单根、无根单裸、单裸无底后裔、有序。"""
    if not A or not n.check(A) or A[0]:
        raise ValueError("不是非空有序表")
    out=[]
    cur=1
    while cur<len(A):
        if not A[cur][0]:raise ValueError("不止一个根")
        if not weak(A,cur):
            cur+=1
            continue
        i,j=packet(A,cur)
        if i!=cur or n.winner(A[cur])[0]==0:
            raise ValueError("无效的弱区或根单裸")
        if any(k+1<len(A) and A[k+1][k] for k in range(i,j+1)):
            raise ValueError("单裸有底后裔")
        out.append(j-i+1)
        cur=j+1
    return frozenset(out)


def failures(A):
    """最早失败整片中所有返回对的实际首差位置。"""
    g=n.scan(A)
    if not g:return ()
    x=g[3]
    r=packet(A,x)[1]if weak(A,x)else x
    out=[]
    for m in range(1,r):
        if weak(A,m):continue
        for a in range(m):
            if A[m][:a]!=A[a]:continue
            w=m-a
            for j in range(m+1,r+1):
                want=n.copy(A,a,m,A[j-w])
                if want==A[j]:continue
                if n.higher(A[j],want):
                    v=a+((j-a-1)//w)*w
                    out.append((a,w,n.succ(A[m][a]),j,v,j-v+a))
                break
    assert out
    return tuple(out)


def choose(A):
    f=failures(A)
    return min(f,key=lambda g:(g[1],g[0]))if f else None


def change(A,g):
    a,w,h,x,v,f=g
    assert not any(weak(A,j)for j in (a,a+w,v))
    y=packet(A,x)[1]if weak(A,x)else x
    if not weak(A,x) or h==n.ONE:
        return n.change(A,g)
    c=A[x]
    z=n.winner(c)[0]
    assert z>v and c[v]==n.ONE
    assert n.top(c[a:v])<=c[v]
    u=c[:a]+c[v:]
    assert n.higher(u,A[f])and n.winner(u)[0]>a
    assert n.copy(A,a,v,u)==c
    F=A[:f]+tuple(u+(n.ZERO,)*j for j in range(y-x+1))
    b=n.child(A,x,a)
    t=b if y+1<len(A)and A[y+1][b]else y+1
    l=n.end(A,a,h)
    if l>=t:return n.paste(n.split(A,a,h,l),a+1,F)
    return n.paste(A,t,F)


def rebuild(A,keys):
    """同时换为另一份有限正整数弱名字典。"""
    raw=tw.code(n.parents(A))
    vals={w:((),)*keys[len(w)]for w in set(tw.names(raw))}
    return n.rows(tw.build(raw,vals))


def move(A,g,keys):
    """只在保留位置计数，末失败在同一整片中重新定位。"""
    a,w,h,x,v,f=g
    m=a+w
    def position(j):
        i=cur=0
        while i<j:
            if weak(A,i):
                l,r=packet(A,i)
                cur+=keys[r-l+1]
                i=r+1
            else:
                i+=1
                cur+=1
        return cur
    B=rebuild(A,keys)
    for t in failures(B):
        if t[0]==position(a)and sum(t[:2])==position(m):
            return B,t
    raise AssertionError((A,g,B))


def normalize(g,*,verify=True,rename=None,stats=None):
    """g 纯裸父表，输出静态标准表，verify 对照逐列算法。"""
    A=n.rows(g)
    if n.parents(A)!=g or any(z for c in g for p,z in c):
        raise ValueError("须为纯裸有序父表")
    names=support(A)
    if rename:
        u=tuple(rename[k]for k in sorted(names))
        if tuple(sorted(set(u)))!=u or not all(k>0 for k in u):raise ValueError("须为正整数严格重标")
        B=rebuild(A,rename)
    if verify:
        expected=n.normalize(g)
        if rename:expected1=n.normalize(n.parents(B))
    while True:
        t=choose(A)
        if not t:break
        a,w,h,x,v,f=t
        if stats is not None:
            stats["total"]+=1
            stats["packet"]+=weak(A,x)
            stats["excess"]+=weak(A,x) and x<packet(A,x)[1]
            stats["sibling"]+=h==n.ONE
            stats["split"]+=h!=n.ONE and n.end(A,a,h)>=n.child(A,x,a)
            stats["skip"]+=x!=n.scan(A)[3]
            stats["weak-source"]+=weak(A,f)
        C=change(A,t)
        if verify:
            assert n.from_raised_prefix(A,f,a+w),(A,t)
            assert support(C)<=support(A),(A,t,C)
            assert n.higher(C[f],A[f])
            if rename:
                B,s=move(A,t,rename)
                assert n.from_raised_prefix(B,s[-1],sum(s[:2])),(B,s)
                assert change(B,s)==rebuild(C,rename),(A,t,C,B,s)
        A=C
    u=n.parents(A)
    if verify:
        assert u==expected,(g,u,expected)
        if rename:assert n.parents(rebuild(A,rename))==expected1
    return u
