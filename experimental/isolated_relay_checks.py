"""最高组任意串的覆盖、付款、两种移位及启动下一枚标叶。"""
from collections import Counter
from random import Random
from full import raw_steps as raw, weak_y as w, grades as gr
from full.embedding import bt_standard
from low.native_bt import _prefix,_word,bt_step,reachable
from . import isolated_three as it,isolated_relay as ir
from .isolated_three_checks import check
from .isolated_three_cover import Cover,one
from .three import parameters


def start(z,n):
    if not z.plus:raise ValueError
    m=len(z.levels)
    a=raw.step(w.encode(z.y()),n)
    size=len(z.inner)+1
    q=(n+1)*size-1
    f=gr.step(z.form(),q)
    pos=[];state=[]
    for t in range(q+1):
        x=t*(m+1)
        pos.append(x)
        state.append(())
        if t%size==0:
            pos.extend(range(x+1,x+m+1))
            state.extend(z.levels)
    f=f[:pos[-1]+1]
    assert reachable(z.bt(),gr.decode(f))
    return Cover(z,n,a,f,tuple(pos),tuple(state))


def release(a,p,ds,D,g,cnt):
    """从已有工作界 p 得右边带标叶的新主点，保留早价及其证明。"""
    initial=a
    x=len(a)-1
    H=one(p,D)
    Q=one(p,0)
    assert a[g][p]==H
    if a[x][p]<H:
        assert a[x][g]>=Q
        a=raw.cap(a,g,Q,1)[:x+1]
        assert a[x][p]==H
        bound=Q
        cnt['double']+=1
    else:
        bound=H
        cnt['single']+=1
    b=raw.cap(a,p,H,2)
    assert b[:x]==a[:x]
    assert b[x][p]==one(p,D-1)
    for i,t in enumerate(ds):
        assert b[x+i+1]==b[x]+(one(x,t),)+((),)*i
    F=raw.Lookup(b)
    for t in range(x):
        if bound[0][1]>t:
            assert b[x][t]==initial[x][t]
        else:
            v=F.floor(t,bound,strict=True)
            assert min(v,b[x][t])==min(v,initial[x][t])
    for i,t in enumerate(ds):
        q=b[:x+i+2]
        c=raw.step(q,5)
        for j in range(1,6):
            y=x+j*(i+1)
            assert c[y][x]==one(x,t-1)
            for k in range(i):
                assert c[y+k+1]==c[y]+(one(y,ds[k]),)+((),)*k
            for k in range(1,j):
                u=x+k*(i+1)
                assert c[y][u]==one(u,t-1)
        cnt['release_group']+=1
    return b[:x+len(ds)+1]


def stations(c=5):
    cnt=Counter()
    for t in it.terms(c,3):
        a=t.local
        i,j,k=parameters(a.a,a.b)
        plus=i>j-1+int(k==j)
        n=6
        m=len(t.levels)
        init=w.encode(t.y())
        raw0=raw.step(init,n)
        for p in ((0,2+m,(2+m)*3) if plus else (0,)):
            release(raw0,p,t.levels,a.a-2,p+1+m,cnt)
    for t in ir.examples(c,3):
        if not t.plus:continue
        m=len(t.levels)
        a=raw.step(w.encode(t.y()),6)
        p=2*(m+len(t.inner)+1)
        release(a,p,t.levels,t.D,p+m+1,cnt)
    return cnt


def run(D=4,W=3,L=23,seed=1267):
    cnt=Counter()
    rng=Random(seed)
    for z in ir.examples(D,W):
        y=z.y()
        b=z.bt()
        assert w.standard(y) and bt_standard(b)
        assert ir.Rows.read(True,b)==ir.Rows.read(False,y)==z
        cnt['terms']+=1
        if not z.plus:
            for i in (1,2,4):
                p=z.lower(i)
                assert w.step(y,i)==p.y()
                assert bt_step(b,i)<p.bt()<=bt_step(b,i+1)
                cnt['cofinal']+=1
            continue
        for n in range(1,5):
            t=start(z,n)
            t.check(cnt)
            for u in range(L):
                if not t.a:break
                r=0 if len(t.f)>40 else rng.choice([0,0,0,1,1,2])
                t=t.move(r,cnt,u%5==0)
                t.check(cnt)
            q=bt_step(b,n)
            for u in range(2*L):
                if not q:break
                check(z,n,gr.encode(q,check=False),cnt)
                cnt['tables']+=1
                q=bt_step(q,rng.choice((0,0,1,1,2,3)))
                size=len(tuple(_word(q)))
                if size>370 or size>11 and rng.randrange(9)==0:
                    q=_prefix(q,rng.randint(6,min(size,220)))
    print(cnt,flush=True)

if __name__=='__main__':
    import sys
    print(stations(),flush=True)
    run(*map(int,sys.argv[1:]))

