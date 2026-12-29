"""最后的最低行断开以后，在保留实际同胞叶的同时移动一扇检验门。"""
from collections import Counter
from full import weak_y as w,raw_steps as rw
from full.embedding import bt_standard
from low.native_bt import bt_step
try:
    from experimental.fan import Fan,Pack,gr,bare,plus
    from experimental.fan_cover import State
except ModuleNotFoundError:
    from fan import Fan,Pack,gr,bare,plus


def one(z,d):return plus((),z,d)


def pair(d,m):
    if m<2:raise ValueError
    v=Fan(d,(Pack(((0,0),)),)*m)
    a=v.table()
    return v,a[:-1]+((one(0,0),)+a[-1][1:],),v.form()[:-1]+(((m,bare),),)


def check(a,d,p,g,left,n,b=None):
    high=one(p,d+1);low=one(p,0)
    assert a[g][p]==high
    assert all(a[g][i]==low for i in left)
    for i in range(n):
        t=g+1+i
        assert a[t]==a[g]+(low,)+((),)*i,(g,i,a[t],a[g])
    if b is not None:
        assert a[b][p]==one(p,d)
        assert a[b][g]==low
        assert all(a[b][i]==low for i in left)
        assert all(not a[b][s]for s in range(g+1,g+n+1))


def initial(d,m,n,stretch=4):
    v,b,B=pair(d,m)
    a=rw.step(b,n)
    assert w.standard(w.decode(b)) and bt_standard(gr.decode(B))
    assert len(a)==m+n+1
    assert bt_step(gr.decode(B),n)==gr.decode(gr.step(B,n))
    assert State(v,a,gr.step(B,n),tuple(range(len(a))),{}).check(Counter())
    size=m+n
    a=rw.step(a,stretch)
    p=size;g=p+m-1
    left=tuple(range(p+1,g))
    check(a,d,p,g,left,n,p+size)
    return a,p,g,left


def sweep(a,d,p,g,left,n,ref):
    h=one(p,0)
    b=len(a)-1
    assert b>ref
    # g 处截入，旧参数全部进入新 g 以前。新 g 保留所有同胞和所有完整后续单位。
    t=rw.cap(a,g,h,1)
    z=b
    assert t[z][g]<h and t[z][g]
    check(t,d,p,z,left,n,z+ref-g)
    return t,z,z+ref-g


def try_guard(a,d,p,g,left,n,reject,new=3):
    # 若拒绝，倒数第二个同胞为活动点。若成功，倒数第二个同胞为闭合见证。
    assert n>=2
    v=g+n-int(reject)
    check(a,d,p,g,left,n)
    b=rw.step(a[:v+1],new)
    width=v-p
    for i in range(new):
        y=p+i*width;z=g+i*width
        check(b,d,y,z,tuple(h+i*width for h in left),v-g-1,y+width)
    return b,v-g-1,width


def run(D=3,M=5,N=5):
    st=Counter()
    for d in range(D+1):
        for m in range(2,M+1):
            for n in range(1,N+1):
                a,p,g,left=initial(d,m,2*n+2)
                rem=2*n+2
                ref=2*p
                for j in range(n):
                    a,g,ref=sweep(a[:p+3*(ref-p)+1],d,p,g,left,rem,ref)
                    older=g+rem-1
                    b,t,r=try_guard(a,d,p,g,left,rem,False)
                    assert older<r+p and b[p+r][g]==one(p,0)
                    out,s,l=try_guard(a,d,p,g,left,rem,True)
                    assert s==rem-2
                    a=out;rem=s;ref=p+l
                    st['renew']+=1;st['widest']=max(st['widest'],len(a))
                st['points']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
