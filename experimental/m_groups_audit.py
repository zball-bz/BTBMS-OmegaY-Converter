"""独立核验两组三列、每次附加控制、跨组判定与一次性改界。"""
from collections import Counter
from full import weak_y as w
from experimental.m_scale import raw
from experimental.m_packets import A,cap,zero


def unit(p,k=0):
    return w.extend((),p,k)


def verify(d,passed,fail,score):
    count=passed+fail
    n=count+9
    y=w.step(raw(d),n,check=False)
    p=1
    groups=[(q,q+1,q+2)for q in range(2,2+3*(fail+2),3)]
    tail=tuple(range(groups[-1][-1]+1,len(y),3))
    y=y[:tail[-1]+1]

    def charge(x,k=None):
        if k==1 and d==0:return unit(p,1)
        return A(p,x,d,d if k is None else k)

    def check():
        a=w.encode(y,check=False)
        H=unit(p,d+1)
        for i,(q,g,t)in enumerate(groups):
            assert a[q][p]>=H and a[g][p]>=H and a[g][q]>=H
            assert a[t][q]>=charge(q,1) and a[t][g]
            for x in (q,g,t):
                assert all(a[u][x]for block in groups[i+1:]for u in block)
                assert all(a[u][x]for u in tail)
        score['stations']+=1
        score['max']=max(score['max'],len(y))
        return a

    def move(x,price,via=None):
        nonlocal y,p,groups,tail
        a=w.encode(y,check=False)
        old=len(y)-1
        lift=lambda k:k+(old-x if k>=x else 0)
        y=cap(y,x,price,1,via)
        p=lift(p)
        tail=tuple(map(lift,tail[:-1]))
        y=y[:tail[-1]+1]
        groups=[tuple(map(lift,block))for block in groups]
        b=check()
        assert b[:old]==a[:old]
        for k in range(max(0,tail[-1]-old+x+1)):
            assert all(b[lift(k)][lift(i)]==w.moved(t,x,old-x)for i,t in enumerate(a[k]))
            score['moved']+=k
        return lift

    check()
    for i in range(fail):
        Q,G,U=groups[i+1]
        z=Q
        move(Q,unit(p,d+1),G)
        assert check()[groups[i+1][0]][z]>=charge(z)
        # 拒收一次，取早于末右哨的截断作真实访问，原组照旧。
        y=y[:tail[-2]+1]
        tail=tail[:-1]
        check()
    groups=groups[fail:]
    Q,G,U=groups[1]
    z=Q
    move(Q,unit(p,d+1),G)
    for i in range(passed):
        q,g,t=groups[0]
        lift=move(q,unit(p,d+1),g)
        z=lift(z)
        assert check()[groups[0][0]][q]>=charge(q)
    # 先把可能晚出的封闭见证留在新的 U 前。
    U=groups[1][2]
    old_last=tail[-2]
    move(U,zero)
    assert old_last<groups[1][2] and z<groups[1][0]
    q,g,t=groups[0]
    Q,G,U=groups[1]
    a=check()
    assert a[Q][z]>=charge(z) and a[Q][g]and a[Q][t]
    # 良序门排斥。旧 g 和 t 同时仍有到 f(z) 的最低行。
    proof=cap(y,z,charge(z),1,Q)[:len(y)]
    b=w.encode(proof,check=False)
    assert b[-1][g]and b[-1][t]and b[:-1]==a[:-1]
    # 普通首根使用 H，签明真位的支持在 p 前。
    proof=cap(y,p,unit(p,d+1),1,q)[:len(y)]
    b=w.encode(proof,check=False)
    assert b[:-1]==a[:-1]and b[-1][p]>=unit(p,d)
    # 向两个影界转移。
    r=cap(y,t,zero,1)[:len(y)]
    width=len(r)-1-q
    h=q+width
    tt=cap(r,q,charge(q,1),4)[:q+4*width+1]
    b=w.encode(tt,check=False)
    for i in range(4):
        P=q+i*width
        v=g+i*width
        assert b[v][P]>=unit(p,d+1)
        for j in range(i+1,5):
            x=q+j*width
            assert b[x][P]>=charge(P,0) and b[x][v]
            assert b[x][p]>=unit(p,d+1)
            score['ends']+=1
    # 保留旧 q,g 并在 h 侧分配一个全价单址。
    v=g+width
    nextq=len(tt)-1
    y=cap(tt,h,unit(p,d+1),1,v)[:nextq+2*width+1]
    a=w.encode(y,check=False)
    assert a[nextq][q]>=charge(q,0) and a[nextq][g]
    assert a[nextq][h]>=charge(h)
    assert a[-1][q]>=charge(q,0) and a[-1][g]and a[-1][h]>=charge(h)
    score['cases']+=1


def test(maxd=3):
    score=Counter()
    for d in range(maxd+1):
        for passed,fail in ((1,0),(1,1),(2,0)):
            verify(d,passed,fail,score)
    print(dict(score))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
