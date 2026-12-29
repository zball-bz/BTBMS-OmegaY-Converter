"""检查各层的早价格、两次精确标记、余段严格下降。"""
from __future__ import annotations
from collections import Counter
from random import Random
from low.native_bt import _word,_prefix,bt_step
from full import grades as gr
from .direct_user import G,cases
from .fork_rows_cover import word,o


def physical(z,n,f,cnt):
 a=z.D;L=word((a,))
 step=gr.step(z.form(),n)
 T=step[1:]
 def remap(f,g):return gr._move((f,),g)[0]
 def walk(t,head=()):
    st=list(head)
    base=len(st)
    for off,c in enumerate(t):
        x=base+off
        end=next((u for u in range(off+1,len(t)) if not t[u]or t[u][0][0]<x),len(t))
        tail=t[off+1:end]
        cap=gr._move(T,lambda u:u+x)
        assert tail<=cap
        M=(z.M(x),)
        full=tail>=M
        v=0
        if full:
            assert tail[:1]==M and (len(tail)<2 or tail[1]and tail[1][0][0]==x)
            if z.plus:
                v=next((j for j in range(n+1) if tail<cap[:4*j+1]),n+1)-1
                assert v>=0 and tail[:4*v+1]==cap[:4*v+1]
            cnt['filled']+=1
        elif z.t:
            if tail and tail[0]and tail[0][0]==(x,(a,())):
                for u,h in tail[0][1:]:
                    if u==x and h==(z.t-1,()):v+=1
                    else:break
        else:
            while v<len(tail) and tail[v]==G(a,x+v):v+=1
        st.append([full,v,tail,(),None])
        cnt['node']+=1
        W=()
        via=None
        for i,(p,h)in enumerate(c):
            W=o.add(W,gr.key(h,x))
            last=i==len(c)-1
            b,q,body,spent,sat=st[p]
            cnt['slot']+=1
            fixed=b and p>=base and x==p+1
            if fixed:
                assert not tail and c==z.M(p)
                cnt['M']+=1
            elif not b:
                if z.t:
                    assert W<word((a,)+(z.t-1,)*(q+1)),(z,n,x,p,q,W,c,body)
                else:
                    assert W<=L
                    if W==L:
                        assert last and not full and v<q,(z,n,x,p,v,q,full,W,c)
                        cnt['low']+=1
            else:
                assert W<=L,(z,n,x,p,q,W,c,body)
                if W==L:
                    assert last
                    cnt['equal']+=1
                    if spent<L:
                        cnt['G']+=1
                        assert spent<(o.named(p,z.d),)
                        g=lambda j:p if j==0 else j+x-2
                        assert tail<=gr._move(T[2:],g)
                        u=0
                        if not z.plus and not z.rep and full:
                            while u<n and tail>=gr._move(T[2:2*u+5],g):u+=1
                        st[x][4]=(p,u)
                if spent<L and W>=(o.named(p,z.d),):assert last or c[i+1][0]==p
            if sat is not None and b and not fixed:
                gp,count=sat
                assert len(T)>=4
                U=T[3]
                R=tuple((p0,r)for p0,r in U if p0==2)
                back=lambda j:gp if not j else p if j==2 else x
                limit=gr.strength(remap(R,back),x)
                assert W<=limit,(z,n,c,i,x,p,W,limit)
                cnt['F']+=1
                if W==limit:
                    rest=c[i+1:]
                    H=remap(U[len(R):],back)
                    assert rest<=H and all(r==gp for r,h in rest),(z,n,x,p,gp,W,limit,rest,H)
                    cnt['touch']+=1
                    if i and c[0][0]!=p:cnt['indirect']+=1
                    if rest==H:
                        if z.plus:
                            assert not full or v<st[gp][1],(v,st[gp][1])
                            cnt['drop']+=1
                        elif z.rep:
                            assert not tail
                        else:
                            cnt['alias_drop']+=1
                            assert st[x][4] is None
                            via=(gp,count)

            if h[1]:walk(h[1],st)
        if via:
            assert W==L
            gp,count=via
            assert st[x][4] is not None and st[x][4][0]==gp
            assert not full or st[x][4][1]<count,(z,n,x,gp,count,st[x][4],tail)
        st[x][3]=W
        if full:
            assert W<=L
            if W<L:assert W<(o.named(x,z.d),)
        if not full and not z.t and tail:assert W<=L
 walk(f)

def run(D=3,N=27,S=2,seed=319):
 cnt=Counter();rng=Random(seed)
 for z in cases(D):
    cnt[z.name]+=1
    for n in range(1,5):
        b=bt_step(z.bt(),n)
        assert gr.decode(gr.step(z.form(),n))==b
        for trial in range(S):
            v=b
            for i in range(N):
                if not v:break
                f=gr.encode(v,check=False)
                try:physical(z,n,f,cnt)
                except:
                    print('failure',z,n,trial,i,gr.format_compact(f),flush=True);raise
                cnt['tables']+=1
                v=bt_step(v,rng.choice([0,0,1,1,2,2,3]))
                m=len(tuple(_word(v)))
                if m>420 or m>10 and rng.randrange(8)==0:
                    v=_prefix(v,rng.randint(8,min(m,320)))
 print(cnt,flush=True)
if __name__=='__main__':
 import sys
 run(*map(int,sys.argv[1:]))

