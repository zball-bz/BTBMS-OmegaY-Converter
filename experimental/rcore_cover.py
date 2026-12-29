"""最高行在前的多层复制及局部两点。验证 Y 至 BT 的单向覆盖。"""
from full import weak_y as w,raw_steps as raw,grades as gr
from low.native_bt import show_bt
from full.embedding import bt_standard
from experimental.fork_rows_cover import cn,o,write
from collections import Counter
from random import Random

def one(p,d):return w.extend((),p,d)
def high(p,d):return one(p,d+1)
def key(p,d,q,j):return w.extend(high(p,d),q,j)
def ex(x,j,p):return (j,(((x,gr.BARE),(p,gr.BARE)),))
def form(d,r,h,k):
 L=(d,());D=(d+1,())
 U=(ex(r+1,d,r),)+((L,)if d else ())
 G=tuple((r,u)for u in U)+((r,gr.BARE),)+((r-1,D),)
 J=((r+1,ex(r+2,d,r)),)+(((r+1,(h,())),)if h else ())+(((r,(k,())),)if k>h else ())+((r,gr.BARE),)
 return ((),)+tuple(((i,D),)for i in range(r))+(G,J)


def word(d,r,h,k):
 H=high(0,d)
 c=(H,)*(r+1)
 if k==d:return tuple(c[:i]for i in range(r+2))+(c+(key(0,d,r,h),),)
 return tuple(c[:i]for i in range(r+2))+((one(0,d),)+tuple(key(0,d,i,d)for i in range(1,r))+(key(0,d,r,k+1),key(0,d,r,h)),)


class C:
 def __init__(self,t,d,r,h,k):
    self.d,self.r,self.h,self.k=d,r,h,k
    self.t=t
    groups={};self.mark={};self.price={}
    for j,c in enumerate(t):
        for u,b in enumerate(c):
            if not b or b!=high(u,d):continue
            chain=tuple(i for i,e in enumerate(c)if e==high(u,d))
            assert len(chain)<=r+1
            groups[j]=chain
            if len(chain)==r+1:
                self.mark[j]=chain[-1]
        for i,b in enumerate(c):
            if not b:continue
            p,jj=b[0][1:]
            if jj==d+1 and len(b)==2:
                if j not in self.mark or i!=self.mark[j]:self.price[j,i]=((d+1,()),)
                else:self.price[j,i]=(o.named(i,d),)+(((d,()),)if d else ())+(gr.BARE,)
                continue
            if jj<=d:
                a,v=p,b
            else:
                a,v=b[1][1],b[1:]
                assert a in groups and len(groups[a])<=r
            m=v[0][2]
            z=cn.price(v,((),)*(a+1),(m,))if m else ()
            self.price[j,i]=(o.named(a,d),)+tuple(o.named(who,num//2)if num%2 else(num//2,())for num,who in z)
    self.groups=groups

 def check(self,f):
    assert len(self.t)==len(f)
    vv=[]
    for x,c in enumerate(f):
        q=()
        a=[]
        for p,h in c:
            q=o.add(q,gr.key(h,x))
            a.append((p,q))
        vv.append(a)
    for (x,i),P in self.price.items():
        z=x
        while z>i:z=next((p for p,u in vv[z]if u>=P),-1)
        assert z==i,(x,i,self.t[x][i],P,z,show_bt(gr.decode(f[:x+1]))[:500])

 def step(self,f,n):
    x=len(f)-1
    a=raw.step(self.t,n)
    m=C(a,self.d,self.r,self.h,self.k)
    root=w.bad_root(self.t[x])
    if not n or root<0:return m,f[:-1]
    W=max((m.price.get((x,i),())for i in range(root,x)),default=())
    assert W<self.price[x,root],(x,root,W,self.price[x,root])
    return m,write(f,root,W,n,False)

def check(d=1,r=1,h=0,k=0,N=300,seed=383):
 rng=Random(seed);ct=Counter()
 for n in range(1,4):
    orig=word(d,r,h,k)
    a=raw.step(orig,n);f=gr.step(form(d,r,h,k),n);u=C(a,d,r,h,k)
    u.check(f)
    for z in range(N):
       frame=u;b=f;trail=[]
       for _ in range(25):
         if not frame.t:break
         i=rng.choice([0,0,1,2,1,3])if len(b)<23 else 0;trail.append(i)
         try:
            frame,b=frame.step(b,i)
            frame.check(b)
         except:
            print(d,r,h,k,n,z,trail)
            if len(frame.t)<11:print(w.decode(frame.t))
            raise
         ct['moves']+=1
 return dict(ct)


from low.native_bt import reachable

def bypass(d):
 z=gr.step(form(d,1,0,0),1)[:3];p=1;t=2
 v=z[:-1]+(z[-1][:-1]+((0,gr.BARE),),)
 f=gr.step(v,1)
 u=(o.named(1,d),)+(((d,()),)if d else())
 y=write(f,t,u,1,True)
 x=gr.step(y,1)
 assert x[-2]==y[-1][:-1]+((0,(d+1,())),)
 assert x[-1]==gr._move((x[2],),lambda a:a+2)[0]
 assert all(bt_standard(gr.decode(e))for e in(z,v,f,y,x))
 assert reachable(gr.decode(z),gr.decode(v))
 return x

def main(N=50):
 stats=Counter()
 for d in range(6): bypass(d)
 for d in range(4):
  for r in range(1,4):
   for h in range(d+1):
    for k in range(h,d+1):
     y=w.decode(word(d,r,h,k));f=form(d,r,h,k)
     assert bt_standard(gr.decode(f)) and w.standard(y)
     for n in range(4):
       u=C(raw.step(word(d,r,h,k),n),d,r,h,k);b=gr.step(f,n);u.check(b)
       stats["vertices"]+=1
       assert bt_standard(gr.decode(b))
       for z in [0,1,2,3]:
         v,g=u.step(b,z)
         v.check(g)
         assert not g or bt_standard(gr.decode(g)) and reachable(gr.decode(b),gr.decode(g))
         stats['native']+=1
     stats.update(check(d,r,h,k,N=N,seed=9384+d*1000+r*100+h*10+k))
     print((d,r,h,k),stats,flush=True)
if __name__=='__main__': main(12)
