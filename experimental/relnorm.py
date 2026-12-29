from low import static_norm as n
from . import color_normal as cn
from . import active_frame as f
from random import Random
from collections import Counter
from full import weak_y as w, template_self as s
from low.native_bt import show_bt


def normstep(A):
 best=None
 for m in range(2,len(A)-1):
  for a in range(m-1,0,-1):
   if A[m][:a]!=A[a]:continue
   for x in range(m+1,len(A)):
    y=n.copy(A,a,m,A[a+x-m])
    if y==A[x]:continue
    if n.higher(A[x],y):
     k=(x,m-a,a,m)
     if best is None or k<best:best=k
    break
 if best is None:return
 x,W,a,m=best
 v=a+((x-a-1)//W)*W
 return a,W,n.succ(A[m][a]),x,v,x-v+a


def normalize(t):
 A=n.rows(t)
 while True:
  r=normstep(A)
  if not r:return n.parents(A)
  A=cn.change(A,r)


def matrix(h):
 y=(1,2)+h
 p=w.rows(y,check=False)
 C=tuple(tuple((i-5 if i>=6 else 0,())for v,i in c)for c in p[6:])
 return ((),)+C


def probe(h):
 p=matrix(h)
 b=normalize(p)
 c=((),)+f._copy(f.op.EB[1:],1,-1)
 t=c+f._copy(b[1:],1,1)
 h1=(f.sf.tg.HEAD,)+f._copy(t[1:],0,1)
 return p,b,h1


def samples(N,seed=1221,tries=16):
 rng=Random(seed)
 for _ in range(N):
  h=f.op.FY
  for j in range(rng.randrange(2,5)):
   h+=(h[-1]*2,)
  for _ in range(tries):
   a=rng.choice(h[4:])
   q=rng.choice((a+rng.randrange(1,10),a,a*2,rng.randrange(8,2*h[-1]+1)))
   t=h+(q,)
   y=(1,2)+t
   if not s.py.internal(y):continue
   c=w.encode(y,check=False)[-1]
   if not(c[2]>=f.P and all(not v or w.degree(v)==0 for v in c)):continue
   h=t
  yield h


def split(A):
 i=1
 while i<len(A):
  h=n.succ(n.top(A[i]))
  k=n.end(A,i,h)
  if k>i:
   A=n.split(A,i,h,k)
  i+=1
 return A


def y(t):
 rs=n.parents(t)
 def node(c):return tuple(w+5 if w>0 else 2 for w,v in c),False
 from low import plain_y
 base=plain_y.encode((1,2)+f.op.EY)
 return plain_y.decode(base+tuple(map(node,rs[1:])))[2:]


def inflate(A,trace=None):
 i=1
 while i<len(A):
  h=n.succ(n.top(A[i]))
  l=n.end(A,i,h)
  if l<=i:
   i+=1;continue
  T=n.split(A,i,h,l)
  if l+2<len(T)and T[l+2][i]==h:
   a=i+1
   m=l+2
   cmp=0
   for j in range(m+1,len(T)):
    if not T[j][m]:break
    c=n.copy(T,a,m,T[j-m+a])
    if c!=T[j]:
     cmp=1 if n.higher(c,T[j])else -1
     break
   if cmp==-1:
    T=n.paste(T,m,T[:a])
    if trace is not None:trace.append('discard')
  A=T
  i+=1
 return A


def measure(N=1500):
 c=Counter()
 for d in samples(N):
  a,b,z=probe(d)
  trace=[]
  T=inflate(n.rows(b),trace)
  r=y(T)
  c['drop']+=len(trace)
  if r!=d:
   return (d,show_bt(b),r,show_bt(n.parents(T)),s.py.internal((1,2)+r),c)
  c['n']+=1
 return c


def change(t,i):
 s=len(t[i])+1
 u=i+1
 if u>=len(t)or t[u]!=((i,()),)*s:return t
 j=u+1
 while j<len(t):
  c=t[j]
  if c[0][0]<u or (c[0][0]==u and (len(c)<=s or c[s][0]!=u)):break
  j+=1
 if j==u+1:return t
 full= t[u+1:j]
 r=[]
 done=False
 keep=True
 for a,c in enumerate(full):
  p=()
  for b,(w,h)in enumerate(c):
   assert not h
   p+=((w-int(w>=u),()),)
   if w==i:
    keep=a+u+2<j or b+1<len(c)or (j<len(t)and t[j][0][0]>=u)
    done=True
    break
  r.append(p)
  if done:break
 if not done:
  keep=(j<len(t)and t[j][0][0]>=u)or (full[-1][-1][0]==u and len(full[-1])<=s)
 m=u if keep else j
 return t[:u]+tuple(r)+f._copy(t[m:],m,len(r)-(m-u))


def deflate(t):
 for i in reversed(range(1,len(t))):
  t=change(t,i)
 return t


def testdef(N=1500):
 c=Counter()
 for d in samples(N):
  a,b,z=probe(d)
  r=deflate(a)
  if r!=b:
   return d,show_bt(a),show_bt(b),show_bt(r),c
  c['n']+=1
 return c
