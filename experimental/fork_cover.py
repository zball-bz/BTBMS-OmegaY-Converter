"""在原生 Y 步上按源名字直接转成多父付款。"""
from experimental import m_open as o, cnf_upper as cn
from full import weak_y as w, grades as gr
from full.embedding import bt_standard
from low.native_bt import reachable,show_bt,bt_step
from collections import Counter
from random import Random
B=gr.BARE
from .fork_band import Fork
def price(h,d,m0):
 if not h:return ()
 p,k=h[0][1:]
 V=(o.named(p,d),)
 if k==0:return V
 if k==d+1:
    assert len(h)==2
    return V+(((d,()),)if d else ())+ (B,)
 assert k<=d,(h,d)
 return V+tuple((j//2,()) if j%2==0 else o.named(t,j//2) for j,t in cn.price(h,((),)*(p+1),(m0 if k<=m0 else d,)))
def check(y,f,d,m0):
 a=w.encode(y,check=False)
 assert len(y)==len(f)
 nodes=[]
 for x,c in enumerate(f):
  z=();rec=[]
  if c:assert c[0][1]!=B
  for p,h in c:
   z=o.add(z,o.key(x,h));rec.append((p,z))
  nodes.append(rec)
  for i,h in enumerate(a[x]):
    if not h:continue
    W=price(h,d,m0);j=x
    while j>i:j=next((p for p,v in nodes[j]if v>=W),-1)
    assert j==i,(x,i,h,W,y,show_bt(gr.decode(f))[:400])
 return a,nodes
def move(y,f,d,m0,n,cert=True):
 a,nodes=check(y,f,d,m0)
 x=len(y)-1;c=w.bad_root(a[x])
 v=w.step(y,n,check=False)
 if c<0 or not n:return v,f[:-1]
 b=w.encode(v,check=False)
 Q=max(price(b[x][i],d,m0)for i in range(c,x))
 assert Q<price(a[x][c],d,m0),(c,Q,price(a[x][c],d,m0))
 j=next(j for j,(p,W)in enumerate(nodes[-1])if W>Q);p=nodes[-1][j][0]
 keep=f[-1][:j]
 V=nodes[-1][j-1][1] if j else ()
 k=0
 while k<min(len(Q),len(V))and V[k]==Q[k]:k+=1
 keep+=tuple((p,o.unkey(x,h))for h in Q[k:])
 cap=f[:-1]+(keep+((c,B),),)
 if cert:assert bt_standard(gr.decode(cap)) and reachable(gr.decode(f),gr.decode(cap)),(o.disp(f)[:400],o.disp(cap)[:400])
 F=gr.step(cap,n)
 assert F<f
 check(v,F,d,m0)
 return v,F
def test(d,k,count=50,seed=25):
 m0=k-1 if k else d
 rng=Random(seed)
 stat=Counter()
 a=Fork(d,k-1 if k else None)
 b=a.form();y0=a.y()
 assert bt_standard(gr.decode(b))
 for j in range(1,7):
    y1=w.step(y0,j)
    f0=gr.step(b,j)
    assert f0==a.code(j)
    check(y1,f0,d,m0)
    for rep in range(count):
        y,f=y1,f0
        sample=[]
        for i in range(55):
            if not y:break
            n=0 if len(y)>20 else rng.choice([0,0,0,1,1,2])
            sample.append(n)
            try:y,f=move(y,f,d,m0,n,not rep%12)
            except:print(d,k,j,sample,y,o.disp(f)[:360]);raise
            stat['steps']+=1
 return stat
def test_all(n):
    count=Counter()
    for d in range(4):
        for k in [None,*range(1,d+2)]:
            count.update(test(d,k,n))
    return count
if __name__=="__main__":
    import sys
    print(test_all(*map(int,sys.argv[1:])))
