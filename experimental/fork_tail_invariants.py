from experimental.fork_tail_cover import *
def verify(x,stat):
 a=x.a;pos=x.pos
 if not a:return
 v=x.plan
 d=x.d
 x.features()
 for t,c in enumerate(a):
    if t in x.roots:
        p=x.roots[t]
        assert p<t and p in x.types
        D=fee(v,pos[p])
        for i,h in enumerate(c):
            if not h:continue
            if h[0][1] not in x.roots:
                assert x.price(h,t)<=D,(v,t,p,i,h,x.price(h,t),D)
            else:
                u=h[0][1]
                assert u>p and x.roots[u]==p
    for i,h in enumerate(c):
        if not h:continue
        j=h[0][1]
        if j in x.roots:
            assert t in x.roots and x.roots[t]==x.roots[j],(v,i,h,t)
    costs=sorted((h,x.price(h,t))for h in set(c)if h)
    assert all(r[1]<s[1]for r,s in zip(costs,costs[1:])),(v,costs,x.types)
    stat['checks']+=len(costs)
def run_more(d,N=210):
 rng=Random(997)
 st=Counter()
 for v in samples(d,N,7752):
    for n in (0,1,2):
        a=start(v,n)
        trace=[]
        for k in range(40):
            if not a.a:break
            verify(a,st)
            r=0 if len(a.a)>25 or len(a.f)>180 else rng.choice([0,0,0,1,1,1,2,3])
            trace.append(r)
            try:a=a.move(r)
            except:print(v,n,trace,flush=True);raise
            st['moves']+=1
 print(d,st)
if __name__=='__main__':
 import sys
 run_more(*map(int,sys.argv[1:]))
