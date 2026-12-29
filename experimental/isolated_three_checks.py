"""所有三位共根类型在高标叶后，核对 BT 真后裔的分期上界。"""
from __future__ import annotations

from collections import Counter
from random import Random
from low.native_bt import bt_step,_word,_prefix
from full import grades as gr
from . import isolated_three as it
from . import isolated_relay as ir
from .three import parameters
from .fork_rows_cover import word
from . import m_open as op

def remap(c,g):return gr._move((c,),g)[0]

def bodyinfo(body,M,x,n,plus,w,cap):
    i=0
    for c,b in zip(body,M):
        if c!=b:break
        i+=1
    if i==len(M):
        q=0
        if plus:
            while q<n and body[:(q+1)*w]==cap[:(q+1)*w]:
                q+=1
            if body[q*w:q*w+i]!=gr._move(M,lambda s:s+q*w):
                q-=1
        return i,q
    e=M[i][0][1][0]
    k=0
    if i<len(body):
        for p,h in body[i]:
            if p!=x or h!=(e,()):break
            k+=1
    return i,k

def check(z,n,t,cnt):
    m=len(z.levels)
    if isinstance(z,ir.Rows):
        assert z.plus
        d=z.d
        plus=crest=True
    else:
        v=z.local
        d=v.d
        i,j,k=parameters(v.a,v.b)
        plus=i>j-1+int(k==j)
        crest=j==d+1 and (plus or k>0)
    width=m+2-int(crest)
    T=gr.step(z.form(),n)[1:]
    def walk(f,prior):
        st=list(prior)
        start=len(st)
        for j0,c in enumerate(f):
            x=start+j0
            end=next((q for q in range(j0+1,len(f)) if not f[q]or f[q][0][0]<x),len(f))
            tail=f[j0+1:end]
            key=gr._move(tail,lambda p:(0,p) if p<x else (1,p-x))
            cap=gr._move(T,lambda p:p+x)
            assert tail<=cap
            M=it.labels(z.levels,x)
            a,l=bodyinfo(tail,M,x,n,plus,width,cap)
            assert l>=0
            st.append([a,l,tail,key,None])
            cnt['positions']+=1
            if a==m:cnt['all']+=1
            cost=()
            for q,(p,r) in enumerate(c):
                cost=op.add(cost,gr.key(r,x))
                b,u,body,pkey,sat=st[p]
                cnt['fees']+=1
                special=p>=start and 0<x-p<=b
                if special:
                    assert not tail and c==it.labels(z.levels,p)[x-p-1]
                    cnt['mark']+=1
                elif b<m:
                    assert cost<word((z.levels[b]-1,)*(u+1))
                    cnt['outer']+=1
                else:
                    first=remap(T[m],lambda h:h+p)
                    bound=gr.strength(first,p+m+1)
                    assert cost<=bound,(z,n,x,p,c,cost,bound)
                    cnt['cap']+=1
                    if cost>=(op.named(p,d),):
                        assert q==len(c)-1 or c[q+1][0]==p
                        if q==len(c)-1:
                            assert key<pkey
                    if cost==bound:
                        assert q==len(c)-1
                        cnt['sat']+=1
                        if not crest:
                            st[x][4]=(p,u)
                            if plus:
                                assert tail<=gr._move(T[m+1:],lambda y:p if not y else y-(m+1)+x)
                        elif plus and a==m:
                            assert l<u
                            cnt['crest_drop']+=1
                        elif not plus:assert not tail
                if sat is not None:
                    gp,paid=sat
                    assert len(T)>m+1
                    body0=T[m+1]
                    V=tuple((r0,h0)for r0,h0 in body0 if r0==m+1)
                    W=gr.strength(remap(V,lambda z:gp if not z else z-m-1+p),p+1)
                    assert cost<=W,(z,n,c,x,gp,W,cost)
                    if cost==W:
                        cnt['hit']+=1
                        rest=c[q+1:]
                        assert all(t0==gp for t0,h0 in rest)
                        pay=remap(body0[len(V):],lambda z:gp if z==0 else x)
                        assert rest<=pay
                        if c[0][0]!=p:cnt['indirect']+=1
                        if rest==pay:
                            if plus and a==m:
                                assert l<paid
                                cnt['drop']+=1
                            if not plus and not k:
                                def count(body,start):
                                    def run(u):
                                        return remap(body0,lambda s: gp if s==0 else s-m-1+u)
                                    return next((i for i in range(len(body)) if body[i]!=run(start+i)),len(body))
                                assert count(tail,x)<count(body,p)<=n
                                cnt['alias_drop']+=1
                            if not plus and k:assert not tail
                if r[1]:walk(r[1],st)
            if a==m:assert cost<(op.named(x,d),),(z,n,x,c,cost,tail)
    walk(t,())


def run(D=4,R=2,B=6,seed=28111):
    rng=Random(seed)
    cnt=Counter()
    for z in it.terms(D,R):
        cnt['point']+=1
        for n in range(6):
            b0=bt_step(z.bt(),n)
            assert gr.decode(gr.step(z.form(),n))==b0
            for u in range(B):
                b=b0
                for _ in range(34):
                    if not b:break
                    t=gr.encode(b,check=False)
                    try:check(z,n,t,cnt)
                    except:
                        print('failure',z,n,u,op.disp(t)[:492],flush=True)
                        raise
                    cnt['tables']+=1
                    b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                    size=len(tuple(_word(b)))
                    if size>420 or size>15 and rng.randrange(13)==0:
                        b=_prefix(b,rng.randint(12,min(390,size)))
    print(cnt,flush=True)

if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

