"""沿实际单步把最后一数降到第三个位置的重读，再强制多份展开。"""
from collections import Counter
from .paid_four import Paid
from .paid_clone import inputs,make,replay,w,gr,raw
from low.native_bt import reachable

def reopen(v,m,n,st,cert=False):
    s=make(v,m,cert)
    s.audit(st)
    # 要求 e(z,end)>0；在某一列是末数时可以连续减一而不改更早的列。
    x=len(s.a)-1
    z=2
    assert s.a[x][z]
    restored=raw.cap(s.a,z,s.a[x][z],1)[:x+1]
    low=w.decode(restored,check=False)[-1]
    old=w.decode(s.a,check=False)[-1]
    assert low<old
    for j in range(old-low):
        source=s
        t=s.step(1,st)
        replay(s,t,1,st)
        st['discount']+=1
        while len(t.a)>x+1:
            t=t.step(0,st)
            st['delete']+=1
        s=t
        s.audit(st)
        inputs(s,st)
        if cert and (j==0 or j+1==old-low):
            assert reachable(gr.decode(source.f),gr.decode(s.f))
            st['path']+=1
    assert s.a==restored
    assert w.bad_root(s.a[x])==(0 if v.z.phase=='+' else 1)
    t=s.step(n,st,cert)
    replay(s,t,n,st)
    t.audit(st)
    inputs(t,st)
    st['triggers']+=1
    st['active'if v.active else 'ordinary']+=1
    return t

def reenter(n,st):
    """真正最低档也能先移到第二份主点，再多次提起第一位的真实名字。"""
    v=Paid(4,11,13)
    s=make(v,2,True)
    s=s.step(0,st).step(0,st)
    s.audit(st)
    assert w.bad_root(s.a[-1])==5
    s=s.step(1,st)
    s.audit(st)
    assert s.a[-1][5]==w.extend((),0,0)
    s=s.step(3,st,True)
    s.audit(st)
    x=len(s.a)-1
    assert x==11
    while w.bad_root(s.a[-1])!=5:
        t=s.step(1,st)
        replay(s,t,1,st)
        while len(t.a)>x+1:t=t.step(0,st)
        assert len(t.a)==x+1
        t.audit(st)
        s=t
    t=s.step(1,st)
    while len(t.a)>x+1:t=t.step(0,st)
    t.audit(st)
    assert w.bad_root(t.a[-1])==4
    a=t.step(n,st,True)
    replay(t,a,n,st)
    a.audit(st)
    inputs(a,st)
    st['second_root']+=1
    return a

def run(D=5,N=9):
    st=Counter()
    for m,n in ((2,5),(3,12),(2,25)):
        for c in (15,16,17,18):
            reopen(Paid(4,11,c),m,n,st,n<=5)
    for n in (2,12):
        reenter(n,st)
    for a in range(4,D+1):
        from .paid_four import Tier,Three
        from .three import mass
        for b in range(a+2,Three(a,1).top):
            h=Tier(a,b)
            if h.phase!='-':continue
            edge=b+mass(a,h.j-1)+2
            for c in (edge-1,edge,edge+1):
                v=Paid(a,b,c)
                assert v.cut and v.active
                reopen(v,1,N,st)
    print(st)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))
