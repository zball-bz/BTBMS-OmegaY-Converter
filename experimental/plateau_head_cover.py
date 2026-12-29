"""在任意正的共同头下，替复制整段安排实际起点。"""
from __future__ import annotations
from collections import Counter
from random import Random
from full.plateau_head import Head,Plateau,line
from full import weak_y as w,raw_steps as raw,grades as gr
from .plateau_cover import Body,B,word,write,reachable,prefix

def start(z,n,cert=False):
    r,p,g=z.r,z.p,z.g
    a=w.encode(z.y())
    s=w.bad_root(a[-1])-p
    f=z.form()
    t=raw.step(a,n)
    b=raw.step(a,1)[len(a)-1][p+g]
    if g==0:
        if z.tip:
            f=gr.step(f,n+p)
            low={}
        else:
            v=gr.step(f,n+2)
            f=gr.step(v[:-1]+(v[-1][:-1]+((0,B),),),n+p)
            low={p+j*(r+2):(z.local_c-3,j) for j in range(n+1)}
        pos=tuple(i*(r+1)for i in range(p))+tuple(
            x for i in range(p,p+n+1) for x in (*range(i*(r+1),(i+1)*(r+1)),-1)
        )
        if cert:assert reachable(z.bt(),gr.decode(f))
        return Body(z,t,f,pos,{},low)
    selfpaid=w.root(b)==p+g
    if s==g and selfpaid:
        v=gr.step(f,n+5)
        f=gr.step(v[:-1]+(v[-1][:-1]+((g,B),),),n+1)
    else:f=gr.step(f,n+1)
    width=r+2-s
    cut=s+(n+1)*(width-1)
    f=write(f[:cut+1],0,word(z.head),p,cert)
    pos=tuple(i*cut for i in range(p))+tuple(p*cut+i for i in range(s))
    marks={}
    for j in range(n+1):
        i=p*cut+s+j*(width-1)
        pos+=tuple(range(i,i+width-1))+(-1,)
        if selfpaid:
            u=p+g+j*width
            h=w.moved(b,p+s,j*width)
            marks[u]=(prefix(h),u-1 if s<g else p+g-1,(w.degree(h),)*(1 if s<g else n+1))
    if cert:assert reachable(z.bt(),gr.decode(f))
    return Body(z,t,f,pos,marks)

def draw(rng,N=240):
    for i in range(N):
        D=rng.randint(1,4)
        v=tuple(sorted((rng.randint(D,D+2)for _ in range(rng.randint(1,3))),reverse=True))+(D,)
        r=rng.randint(1,4)
        g=rng.randint(0,r)
        if i%3:
            c=line((D,),r)
            n=c[g+1]if i%7==0 else rng.randint(c[g]+2,c[g+1])
            yield Head.lift(v[:-1],Plateau(D,r,n))
        else:yield Head.edge(v,r,g,rng.randrange(len(v)) if g else len(v)-1)

def test(N=240,seed=532,L=24):
    st=Counter()
    rng=Random(seed)
    for i,z in enumerate(draw(rng,N)):
        path=[]
        try:
            n=rng.randint(1,3)
            cert=i%8==0
            t=start(z,n,cert)
            t.check(st,cert)
            st['terms']+=1
            if z.tip:st['edge']+=1
            if z.j<z.p:st['early']+=1
            if not z.g:st['base']+=1
            if cert:st['native']+=1
            for j in range(L):
                if not t.a:break
                k=0 if len(t.a)>27 or len(t.f)>137 else rng.choice([0,0,0,1,1,2])
                path.append(k)
                flag=cert and j in (0,6,11)
                t=t.move(k,st,flag)
                if t.a:t.check(st,flag)
        except:
            print('bad',z,z.g,z.j,n,path,z.y(),gr.format_compact(z.form()),flush=True)
            raise
    print(st)

if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

