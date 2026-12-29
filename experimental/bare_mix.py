"""混合移位。主点以前照旧，最后的给 Q 者移至第一缝，晚见证统一用第二次的正文像。"""
from collections import Counter
from random import Random
try:
    from experimental.bare_ports import initial,one,check,w,rw
except ModuleNotFoundError:
    from bare_ports import initial,one,check,w,rw


def show(c):
    return tuple(tuple((i,j)for _,i,j in val[:-1])for val in c)


def test(d=1,m=2,n=3,extra=0,disp=False):
    a,p,g,left=initial(d,m,n,6)
    # 只选以后各单位的主点和第一高位，或选择前面各组的普通主点。
    step=m+n
    H=one(p,d+1);Q=one(p,0);F=one(p,d)
    prior=tuple(x for x in range(p) if a[p][x])
    old=prior+(p,)+left+(g,)
    if extra:
        for _ in range(extra):
            x=p+step
            a=rw.cap(a,x,one(x,0),1)
    h=len(a)-1
    later=tuple(x for x in range(g+1,h) if a[x][g]>=Q and a[x][p]==F and a[h][x])
    b=rw.cap(a,g,Q,1)
    check(b,d,p,h,left,n)
    z=h+n
    assert b[z][h]==Q and b[z][p]==H
    c=rw.step(b[:z+1],2)
    r=z-p
    f=lambda u:u+r if u>=p else u
    t=lambda u:u if u<g else h if u==g else f(u)
    v=old+later
    if disp:
        print('g,h,p',g,h,p,later)
        for x in (h,z):print(x,show(c[x]))
    # 当前末端变为统一像的后备主点，须仍有同一 Q。
    for i in (f(p),f(p)+r):
        assert c[i][p]==F
        assert c[i][h]==Q
        assert all(c[i][u]==Q for u in left)
    for i,x in enumerate(v):
        for y in v[:i]:
            u,vx=t(y),t(x)
            src=a[x][y];dst=c[vx][u]
            if y<=g:
                assert dst==src,(x,y,src,dst)
            else:
                assert dst==w.moved(src,p,r)
            for centre in old:
                if centre>y:break
                for degree in range(d+2):
                    h0=one(centre,degree)
                    value=rw.Lookup(a).available(y,h0) and src>=h0
                    h1=one(t(centre),degree)
                    val2=rw.Lookup(c).available(u,h1) and dst>=h1
                    assert value==val2,(x,y,centre,degree,src,dst)
    return c


if __name__=='__main__':
    test(0,2,2,0,True)
