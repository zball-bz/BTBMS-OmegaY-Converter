"""对 graded_letters_caps 的独立局部证书。只在测试范围内运行检查。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from itertools import chain
from low.native_bt import _copy, show_bt, parse_bt, _word
from full.embedding import bt_standard
from experimental import graded_letters_caps as G, pulse_caps as P
from experimental.move_caps import _first, _end


def total(v):
    return sum(1 for _ in _word(v))


def strict(R,x):
    return not R or all(p<x and G.earlier(d,x)for p,d in R)


@dataclass(frozen=True)
class Gate:
    forest:tuple
    pos:int
    u:int
    x:int
    fee:tuple
    response:tuple
    stack:tuple
    def parts(self):
        j=P._high(self.forest,self.pos+1,self.u,self.fee,self.u-self.pos)
        A=self.forest[self.pos+1:j]
        if j>=len(self.forest)or self.forest[j][0][0]!=self.u:return A,()
        k=_end(self.forest,j+1,self.u+1)
        return A,_copy(self.forest[j:k],self.u+j-self.pos,self.pos+1-j)
    def head(self,short=False):
        return G.target(self.fee,self.x,self.response,self.u,self.u+1,short)
    @property
    def next(self):
        return self.stack+(G.read(self.head(),self.u+1,self.stack),)
    def packet(self,Y):
        return Y[1:P._high(Y,1,self.u+1,self.fee,self.u+1)]
    def moved(self,X):
        return _copy(X,self.u,1)
    def final(self,X):
        return P._last(X,self.u,self.fee,self.u+2)if X else X
    def high(self,X,fresh=False):
        root=self.u+int(fresh)
        return P._high(X,0,root,self.fee,root+1)==len(X)


def inspect_read(c,z,S,r,st):
    m=G.receipt(r)
    if not m:return
    x,A,R=m;s=P.raise_grade(A,R[0][1])
    p=list(P.weights(c,z)).index(s)
    assert c[p][0]==x and G.data(c[p+1:],z)==R[1:],('real',z,c,m)
    bill=P.BASE
    for h,f in r.slots[:-1]:
        if G.wy.degree(h):assert f==(G.L(G.wy.degree(h)),)
        bill=G.add(bill,f)
    if bill!=A:st['latent']+=1
    assert all(G.earlier(g,z)for g in s),('early',z,c,s)
    for short in {True,False}:
        b=G.target(s,x,R[1:],z,z+1,short)
        t=G.read(b,z+1,S+(r,))
        m2=G.receipt(t)
        assert not m2 or len(m2[2])<len(R),('height',z,c,m,m2)
    st['real']+=1


def local_gate(g:Gate,back,st):
    u=g.u;s=g.fee
    A,W=g.parts()
    B=g.head();Z=g.head(True)
    force=bool(g.response)
    if W:assert W[0]<=B,('head-order',back,u,A,W,B)
    if back:
        assert not A,('residual',u,A,W,B)
        if force:assert W and W[0]>=Z,('not-granted',u,W,B,Z)
        if W and W[0]==B:
            V=g.packet(W);U,hit=_first(V,u)
            assert g.high(U),('recover',u,U,W,B)
            if hit:
                assert g.final(g.moved(U))!=g.moved(U),('earlier',u,U,W,B)
                st['old']+=1
            if U or force:
                low=G.intro(U,u,g.x,s,g.response,u+1,False,())
                assert low<=W,('ceiling',u,low,W,U)
                if low==W:
                    j=g.pos+1+len(W)
                    if j<len(g.forest)and g.forest[j][0][0]==u:
                        k=_end(g.forest,j+1,u+1)
                        assert _copy(g.forest[j:k],u+1+len(W),-len(W))<=low
    else:
        if W and W[0]==B:
            V=g.packet(W)
            assert V<=g.moved(A),('return',u,A,W,B)
            st['equal-head']+=1
        if A:assert g.high(g.final(g.moved(A)),True)
    st['rev'if back else 'fwd']+=1


def local(t,S,back,st,fixed):
    if not t:return t
    base=len(S)
    z=t
    if back:
        rows=[];data=[]
        for c in t:
            q=len(S);r=G.read(c,q,S)
            if any(h for _,h in c):
                d=tuple((p,h if G.earlier(P.price(h,q),fixed) else local(h,S+(r,),True,st,fixed))for p,h in c)
                if d!=c:r=G.read(d,q,S)
                c=d
            inspect_read(c,q,S,r,st)
            S+=(r,);rows.append(c);data.append(G.receipt(r))
        z=tuple(rows)
        for i in reversed(range(len(z))):
            if data[i]:
                x,F,R=data[i];q=base+i;s=P.raise_grade(F,R[0][1])
                gate=Gate(z,i,q,x,s,R[1:],S[:q+1])
                local_gate(gate,True,st)
                z=G.process(z,i,q,x,s,R[1:],len(R)>1,False,True)
    else:
        i=0
        while i<len(z):
            q=base+i;c=z[i];r=G.read(c,q,S)
            inspect_read(c,q,S,r,st)
            S+=(r,);m=G.receipt(r)
            if m:
                x,F,R=m;s=P.raise_grade(F,R[0][1])
                gate=Gate(z,i,q,x,s,R[1:],S)
                local_gate(gate,False,st)
                z=G.process(z,i,q,x,s,R[1:],len(R)>1,False,False)
            if any(h for _,h in c):
                z=z[:i]+(tuple((p,f if G.earlier(P.price(f,q),fixed) else local(f,S,False,st,fixed))for p,f in c),)+z[i+1:]
            i+=1
    return z


def check_movement(g:Gate,st):
    q=g.u;S=g.stack
    A,W=g.parts()
    B=g.head()
    beta=lambda u:G.through(u,q,g.fee,S)
    U=beta(A)
    assert U<=A and beta(U)==U,('beta',q,A,U)
    if W:
        assert W[0]<=B,('ordinary',q,W,B)
    st['checked']+=1
    active=U<A
    if not active and (not W or W[0]!=B):return
    raw=local(A,S,True,st,q)
    if active:
        st['moving']+=1
        V=g.moved(raw)
        measure=g.moved(G.bare_end(A,q+1,S))
        if g.final(measure)!=measure:
            V=g.final(V)
        elif g.final(V)!=V:
            st['suppressed']+=1
        fresh=local(V,g.next,False,st,q)
        assert g.high(fresh,True),('escaped',q,A,fresh)
        st['changed']+=int(fresh!=g.moved(A))
        st['opened']+=int(fresh!=V)
        st['packed']+=int(A!=raw)
        U1=local(fresh,g.next,True,st,q)
        assert U1==V
        back,_=_first(U1,q)
        assert back==raw
        assert local(back,S,False,st,q)==A
    if W and W[0]==B:
        Z=g.packet(W)
        F=local(Z,g.next,True,st,q)
        x,hit=_first(F,q)
        assert F<=g.moved(raw),('compat',q,A,W,F,raw)
        pi=local(x,S,False,st,q)
        assert pi<=A
        if hit:
            st['preturn']+=1
            Y=g.moved(x)
            L=g.moved(G.bare_end(pi,q+1,S))
            assert g.final(Y)!=Y and g.final(L)!=L,('pre-descent',q,x,pi,W,L)
        if pi:assert G.intro(pi,q,g.x,g.fee,g.response,q+1,True,S)<=W
        if active and (B,)+fresh<W:st['overshadowed']+=1
        st['overlap']+=1


def run(source,show=False):
    st=Counter()
    op=G.process
    def hook(t,i,q,x,s,R,force,protected,back,stack=()):
        if protected and not back:
            g=Gate(t,i,q,x,s,R,stack)
            check_movement(g,st)
        return op(t,i,q,x,s,R,force,protected,back,stack)
    seen=set();G.process=hook
    try:
        for t in source:
            if not t or not all(t[1:])or t in seen or not bt_standard(t):continue
            seen.add(t)
            try:
                v=G.inflate(t)
                assert G.deflate(v)==t
            except Exception as e:print('failed',show_bt(t),str(e)[:300],flush=True);raise
            st['input']+=1
            if show and st['input']%500==0:print(st,flush=True)
    finally:
        G.process=op
    return dict(st)


def examples():
    for d in range(1,4):
        for n in range(3,8):
            for l in range(1,4):
                for m in range(1,4):
                    b=((),((0,G.K(1,1)*d),),((1,()),)*n,((0,G.K(3,3)*(d-1)+G.K(3,0)),)+((0,()),)*(l+1))
                    r=G.read(b[-1],3,G.flags(b[1:-1],1,(G.ROOT,)))
                    x,A,R=G.receipt(r)
                    yield b+tuple(G.target(P.raise_grade(A,R[0][1]),x,R[1:],3,z,True)for z in range(4,4+m))


if __name__=='__main__':
    from experimental.graded_letters_checks import corpus,words
    import sys
    op,*args=sys.argv[1:]
    src=examples()if op=='repeat' else (corpus if op=='random'else words)(*map(int,args))
    print(run(src,True))
