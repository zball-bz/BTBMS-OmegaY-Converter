from random import Random
from collections import Counter
from full import raw_steps as raw
try:
 from .early_global import *
 from .global_fork_cover import Frame,align,write,read
except ImportError:
 from early_global import *
 from global_fork_cover import Frame,align,write,read


def begin(v,n,cert=False):
    a=raw.step(v.table(),n)
    count=n+(n+1)*int(bool(v.extra))
    f=v.branch(count+int(bool(v.head)))
    f,pos=align(v,f,v.r+1+v.m+count*v.width,cert)
    marks={}
    if v.selfpaid:
        for i in range(n+1):
            g=v.q+1+i*v.ywidth
            J=w.moved(w.moved(prefix(v.mu),0,v.p),v.p+v.s,i*v.ywidth)
            for u in range(len(v.extra)+1):marks[g+u]=J,g-1,(w.degree(v.mu),)+v.extra
            if v.extra:
                anchor=pos[g]
                cut=pos[-v.width]
                block=cut-anchor
                W=tuple((i,())for i in v.head)+read(v.fee[:-1],{i:pos[g-1-v.r+i]if i>=v.s else pos[v.p+i]for i in range(v.r+1)})
                f=write(f[:cut+1],anchor,W,len(v.extra),cert)
                pos=pos[:g+1]+tuple(anchor+t*block for t in range(1,len(v.extra)+1))+tuple(x+block*len(v.extra)for x in pos[g+1:-v.width])
    f=f[:pos[-1]+1]
    return Frame(v,a,f,pos,marks,v)


def run(N=300,seed=7348):
    out=Counter();rng=Random(seed)
    for t in range(N):
        v=sample(rng)
        if v.selfpaid and t%2:
            v=Foreign(v.levels,v.r,v.mu,v.k,v.s,1,tuple(sorted((rng.randrange(w.degree(v.mu)+1)for u in range(2)),reverse=True)))
            out['wide']+=1
        for n in range(3):
            path=[]
            try:
                x=begin(v,n,n==0).check(out)
                for j in range(21):
                    if not x.a:break
                    p=0 if len(x.a)>30 else rng.choice((1,1,0,0,2,3))
                    path.append(p)
                    x=x.move(p,out,n==0 and j==0)
                    if x.a:x.check(out)
                    out['steps']+=1
            except:print(v,n,path);raise
        out['rows']+=1
    return out


if __name__=='__main__':print(run())
