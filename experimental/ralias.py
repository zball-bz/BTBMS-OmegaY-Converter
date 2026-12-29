"""多层全局标记以后的首个高位零次负号。"""
from collections import Counter
from random import Random
from full import weak_y as w, raw_steps as rw, grades as gr
from full.embedding import bt_standard
from low.native_bt import bt_step,_word,_prefix,show_bt
from experimental.fork_rows_cover import cn,o,write
try:
 from .rcore_cover import ex,high,one,key,C
except ImportError:
 from rcore_cover import ex,high,one,key,C


def word(d,r):
 H=high(0,d);g=r+1
 return tuple((H,)*i for i in range(g+1))+((one(0,d),)+tuple(key(0,d,i,d)for i in range(1,g))+(key(0,d,g,0),),)


def U(x,p,d):
 return (ex(x,d,p),)+(((d,()),)if d else ())


def form(d,r):
 D=(d+1,());Z=(r-1,D)
 return ((),)+tuple(((i,D),)for i in range(r))+(tuple((r,H)for H in U(r+1,r,d)) +((r,gr.BARE),Z),tuple((r+1,H)for H in U(r+2,r,d))+((r+1,gr.BARE),))


def inspect(b,d,r,stats):
 D=(d+1,())
 def walk(f,t0,layer):
    stack=list(t0)
    for c in f:
       x=len(stack)
       v=()
       a=-1
       for i,(p,h)in enumerate(c):
         v=o.add(v,gr.key(h,x))
         stats['fees']+=1
         assert v<=(D,)
         deep,z,q=stack[p]
         if deep==r:
           B=(o.named(p,d),)+(((d,()),)if d else ())+ (gr.BARE,)
           assert v<=B
           if v==B and i+2==len(c)and c[i+1]==(z,D):
              a=p
              stats['anchors']+=1
         if q>=0:
            W=(o.named(q,d),)+(((d,()),)if d else ())
            assert v<=W,(x,p,q,v,W,show_bt(b))
            stats['restricted']+=1
            if v==W:
                stats['exact']+=1
                if layer: stats['internal']+=1
                if any(k!=p for k,H in c[:i+1]): stats['cross']+=1
       z=c[-1][0] if v==(D,) else -1
       depth=stack[z][0]+1 if z>=0 else 0
       assert depth<=r
       stack.append((depth,z,a))
       for _,(_,h)in c:
          if h:walk(h,stack,layer+1)
 walk(gr.encode(b,check=False),[],0)


def run(reps=300,seed=5180):
 st=Counter();rng=Random(seed)
 for _ in range(reps):
    d=rng.randint(0,4);r=rng.randint(1,4);j=rng.randrange(1,8)
    b=gr.decode(form(d,r))
    assert bt_standard(b)
    b=bt_step(b,j)
    for _ in range(50):
       if not b:break
       inspect(b,d,r,st);st['states']+=1
       b=bt_step(b,rng.choice((0,0,1,1,2,2,3)))
       n=len(tuple(_word(b)))
       if n>840:break
       if n>120 or n>8 and rng.random()<.08:b=_prefix(b,rng.randrange(1,n))
 return st

if __name__=='__main__':print(run())

def cover(d,r,n,st,steps=8,seed=734,cert=1):
    from low.native_bt import reachable
    y=word(d,r)
    b=form(d,r)
    assert w.standard(w.decode(y))
    assert bt_standard(gr.decode(b))
    init=rw.step(y,n)
    v=C(init,d,r,d,d)
    b=gr.step(b,n)
    assert bt_standard(gr.decode(b))
    v.check(b)
    st['branches']+=1
    rng=Random(seed+n+r*72+d*311)
    for k in range(steps):
        c,f=v,b
        for i in range(20):
            if not c.t:break
            j=rng.choice((0,1,2,1,3)) if len(f)<16 else 0
            c,g=c.step(f,j)
            c.check(g)
            if i<cert:
                assert bt_standard(gr.decode(g))
                assert reachable(gr.decode(f),gr.decode(g))
                st['native']+=1
            f=g
            st['moves']+=1


def mark_motion(d,r,n=3):
    # 每组 q 加 n 个 g，保留最初 5 组主点作指示。
    a=rw.step(rw.step(word(d,r),n),8)
    q=r
    price=key(0,d,q,d);g1=q+1;g2=q+2
    assert a[g2][q]==high(0,d)
    steps=n+1
    right=tuple(q+s*steps for s in range(1,9))
    b,s,f=rw.insert(a,right,g2,price)
    c,u,h=rw.insert(b,s,q,high(0,d),f(g2))
    assert a[g1][q]==high(0,d)
    assert a[-1][g1]==a[-1][g2]==price
    for y in (h(q),)+u:
        assert c[y][q]==price
        assert c[y][g1]==price
        assert c[y][g2] and c[y][g2]<price
    return len(c)


def full():
    a=Counter()
    for d in range(4):
        for r in range(1,5):
            for n in range(5):
                cover(d,r,n,a)
                if n>=2:mark_motion(d,r,n);a['motion']+=1
    print(a)
