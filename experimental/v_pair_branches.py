"""在单一真支中先放出最后一组，再把第一组的旧根向后推一位。"""
from __future__ import annotations
if __package__:
    from .v_pair import raw, _run, _lower, _match, _shift, _fire, w, tower
else:
    from v_pair import raw, _run, _lower, _match, _shift, _fire, w, tower
from low.native_bt import bt_step


def test(d,k,j,gates=2,push=2,tail=4):
    if j<=0 or tail<2:raise ValueError("至少一组，至少两个储备点")
    y=_run(raw(d,k),j)
    y=_run(y,tail+1)
    a=w.encode(y[:-1],check=False)
    y=y[:-1]+(y[-2]+2,)
    f=tuple(range(len(a)))
    x=len(y)-1
    width=x-w.cut(y,check=False)[2]
    count=1+gates+(j-1)*gates+push+1
    rail=[x+i*width for i in range(count+1)]
    y=_run(y,count+1)[:rail[-1]+1]
    def prepare(c,u,h):
        nonlocal f,a,y,rail
        _match(a,y,f)
        z=_lower(y,f[c],f[u],_shift(h,f))
        w0=rail[-1]-f[c]
        a=_fire(a,c,u,h)
        f=f[:u]+tuple(i+w0 for i in f[c:])
        rail=[i+w0 for i in rail[:-1]]
        y=_run(z,1)[:rail[-1]+1]
        _match(a,y,f)
    prepare(1,2,w.extend((),1,d+1))
    p=2
    for i in range(j):
        for m in range(gates):
            prepare(p,p+1,w.extend((),p,d+1))
            p+=1
        p+=2
    primary=[2+gates+i*(gates+2)for i in range(j)]
    end=len(a)-1
    for p in range(2,end):
        if p in primary:
            assert a[p+1][p]==w.extend((),p,d+1)
            assert all(a[z][p]==w.extend((),p,k)for z in range(p+2,end+1))
        elif p-1 not in primary:
            assert all(a[z][p]==w.extend((),p,d)for z in range(p+1,end+1))
        else:
            assert all(a[z][p]==w.extend((),0,0)for z in range(p+1,end+1))
    q=primary[-1]
    prepare(q,end,w.extend((),q,k))
    old=end
    end+=end-q
    assert a[old][q]==w.extend((),q,k-1)
    for i in range(push):
        prepare(old,old+1,w.extend((),old,d+1))
        old+=1;end+=1
    assert a[end][old]==w.extend((),old,k)
    for v in range(old-push,old):
        assert a[end][v]==a[old][v]==w.extend((),v,d)
    return len(y)


from full.embedding import bt_standard
from low.native_bt import _word,_prefix,show_bt
from experimental.strong_anchors import K,I
from experimental import dormant as dm
from collections import Counter
from random import Random


def mark(d,k,j):
    if type(j) is not int or j<1:raise ValueError("至少一组")
    g=tower(d,k,j)
    return g+(((j,K(j+1,j+1)*d+K(j+1,j-1)),(j,K(j+1,j+1)*d+I(j+1))),)


def point(d,k,j):
    if type(j) is not int or j<1:raise ValueError("至少一组")
    t=w.step(raw(d,k),j,check=False)
    return (1,d+3,d+4)+t[1:]


def translate(bt,x):
    x=tuple(x)
    if bt:
        if len(x)<3 or x[0] or len(x[1])!=2:raise ValueError("不是首次活动的正支")
        d=len(x[1][0][1])-1;k=len(x[1][1][1]);j=len(x)-2
    else:
        if len(x)<7 or len(x)%2==0:raise ValueError("需要奇数长度的活动列")
        d=x[1]-3;k=x[5]-d-7;j=(len(x)-5)//2
    if (mark if bt else point)(d,k,j)!=x:raise ValueError("不在这组分支内")
    return (point if bt else mark)(d,k,j)


def verify(maxd=5,maxj=7):
    from experimental.strong_crown import crown
    from full import strong
    count=0
    for d in range(1,maxd+1):
        for k in range(1,d+1):
            for j in range(1,maxj+1):
                y=point(d,k,j)
                b=mark(d,k,j)
                assert bt_standard(b) and w.standard(y)
                r=w.step(raw(d,k),j,check=False)
                assert strong.standard(r) and crown(r)==y
                assert translate(True,b)==y and translate(False,y)==b
                count+=1
    return count


def relative_cut(x,d,q,n):
    L=K(x,x)*d
    return (L+K(x,q),)+(L,)*n


def stats(f,d,k,r,n,out,level=0,stack=()):
    base=len(stack)
    incoming=list(stack)
    for i,c in enumerate(f):
        x=base+i
        follow=0
        while i+follow+1<len(f):
            z=x+follow+1
            u=K(z,z)
            if f[i+follow+1]!=((z-1,u*d+K(z,z-1)),(z-1,u*k)):break
            follow+=1
        def tail(j):
            if i+j+1==len(f):return ()
            return tuple(h for p,h in f[i+j+1] if p==x+j)
        cert=follow
        if follow and tail(follow)>relative_cut(x+follow+1,d,x+follow-1,n):cert+=1
        assert cert<=r,(x,follow,cert,r,show_bt(f))
        shadow=next((p for p in range(x) if tail(0)<=relative_cut(x+1,d,p,n)),None)
        current=(cert,follow,tail(0),shadow)
        incoming.append(current)
        grades=[]
        for p,h in c:
            while grades and grades[-1]<h:grades.pop()
            grades.append(h)
            target=(K(x,x)*d+K(x,p),K(x,x)*k)
            out["slots"]+=1
            assert tuple(grades)<=target
            shadow=incoming[p][3]
            if shadow is not None:
                assert tuple(grades)<=relative_cut(x,d,shadow,n)
                out["outgoing"]+=1
            if tuple(grades)==target:
                out["full"]+=1;out["inner"]+=bool(level)
                out["mixed"]+=len(c)>2
                assert cert<incoming[p][0],(x,p,current,incoming[p],show_bt(f))
                if incoming[p][0]==1:
                    out["boundary"]+=1
                    assert tail(0)<=relative_cut(x+1,d,p,n),(x,p,current,incoming[p],show_bt(f))
            if h:stats(h,d,k,r,n,out,level+1,tuple(incoming))


def physical(maxd=4,N=140):
    r=Random(67941)
    out=Counter()
    for d in range(1,maxd+1):
        for k in range(1,d+1):
            for i in range(N):
                j=r.randint(1,5)
                u=mark(d,k,j)
                assert bt_standard(u) and tower(d,k,j)<u<tower(d,k,j+1)
                n=r.randrange(7)
                b=bt_step(u,n)
                for _ in range(60):
                    if not b:break
                    out["tables"]+=1
                    stats(b,d,k,j,n,out)
                    b=bt_step(b,r.choice([0,0,0,1,1,1,2,3,4]))
                    size=len(tuple(_word(b)))
                    if size>1200:break
                    if size>220 or size>5 and r.random()<.14:
                        b=_prefix(b,r.randrange(max(2,size//4),size))
    return out



if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))
