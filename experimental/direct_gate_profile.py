"""首段和次段的物理检查。"""
try:from .direct_gate import *
except ImportError:from direct_gate import *
from low.native_bt import _word,_prefix,bt_step

def inspect(v,n,f,st):
    P=tuple((k,())for k in v.prefix)
    C=P+(v.C,)
    def cap(z):return C+(o.named(z,v.d),)+((v.d,()),)*bool(v.d)+(bare,)
    def model(s):return gr._move(top,lambda i:s+i)
    def second(z,s):return gr._move(top[v.z:],lambda i:i+z-v.z if i>=v.z else s)
    top=v.btstep(n)[1:]
    def walk(f,stack):
        nodes=list(stack)
        for i,c in enumerate(f):
            x=len(nodes)
            end=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
            T=f[i+1:end]
            expected=model(x)
            assert T<=expected,(x,T,expected)
            head=expected[:v.width]
            anchor=T>=head
            if anchor:assert T[:v.width]==head
            tip=head[:-1]+(head[-1][:-1],)
            sub=None;count=None
            if not anchor and len(T)>=v.width and T[:v.m]==head[:-1]:
                last=T[v.m];k=len(tip[-1])
                if len(last)>k and last[:k]==tip[-1]:
                    a0=last[k][0];assert a0<x
                    sub=a0;st['old']+=1
                    seg=second(x,a0)
                    if T<=seg:
                        count=0
                        while count<n and len(T)>=(count+1)*v.width and T[:(count+1)*v.width]==seg[:(count+1)*v.width]:count+=1
            W=();actor=[];renew=[];nextroot=None
            for j,(p,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                assert W<=cap(p)
                if W==cap(p):
                    assert j+1==len(c)
                    actor.append((p,1))
                old=nodes[p]
                if old['anchor'] and old['pub']<C and W>=C:
                    if W==C and j+1==len(c):
                        assert T<=second(x,p)
                        st['anchor']+=1
                    else:
                        assert p<x<=p+v.width and c==model(p)[x-p-1] and T==model(p)[x-p:v.width]
                for z,k in old['actor']:
                    if nodes[z]['anchor']:continue
                    upper=P+tuple((d,())if r<0 else o.named(z,d) for d,r in v.W)
                    assert W<=upper,(x,z,k,p,W,upper)
                    if W==upper:
                        R=tuple((a,gr.key(u,x))for a,u in c[j+1:])
                        row=model(z)[k]
                        target=tuple((a,gr.key(u,z+1+k))for a,u in row[len(P)+len(v.W):])
                        if k<v.m:
                            assert R<=target
                            if R==target:actor.append((z,k+1))
                        else:
                            short=target[:-1]
                            assert R<target,(x,k,z,R,target)
                            if len(R)>len(short)and R[:len(short)]==short:
                                b=R[len(short)][0]
                                assert nodes[z]['sub'] is not None and b<=nodes[z]['sub']
                                if b==nodes[z]['sub']and nodes[z]['count']is not None:
                                    pay=tuple((b,h)for h in C)
                                    assert R[len(short):]<=pay
                                    if R[len(short):]==pay:
                                        assert T<second(x,b)[:nodes[z]['count']*v.width],(v,b,x,z,T,nodes[z]['count'])
                                        st['renew']+=1
                        st['equal']+=1
                st['slots']+=1
            if W<C:assert sub is None,(v,x,T,sub,W)
            nodes.append(dict(T=T,actor=actor,count=count,sub=sub,anchor=anchor,pub=W))
            for p,(_,t)in c:
                if t:walk(t,nodes)
    walk(f,[])

def test(N=170,seed=783):
    st=Counter();rng=Random(seed)
    for i in range(N):
        v=gate(sample(rng,4))
        for n in range(1,4):
            b=gr.decode(v.btstep(n));path=[]
            for k in range(45):
                if not b:break
                try:inspect(v,n,gr.encode(b,check=False),st)
                except:print(v,n,path,show_bt(b)[:600]);raise
                j=rng.choice((0,0,1,1,2,3));path.append(j)
                st['tables']+=1
                b=bt_step(b,j)
                l=len(tuple(_word(b)))
                if l>800:break
                if l>150 or l>24 and rng.randrange(10)==0:
                    m=rng.randrange(1,l);b=_prefix(b,m);path.append(-m)
        st['rows']+=1
    return st
if __name__=='__main__':print(test())
