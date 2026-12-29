"""逐次核对先序两端和后序真实历史中高于两裸的全部同额匹配。"""
from __future__ import annotations
from collections import Counter

from experimental import graded_static as g, graded_letters_caps as c, pulse_caps as p
from experimental.graded_preledger import cases
from experimental.move_caps import _end
from full.embedding import bt_standard
from low.native_bt import _key,_word,show_bt
if __package__:
    from .physical_reverse_checks import Node,b_test,cells,returns
else:
    from physical_reverse_checks import Node,b_test,cells,returns


def cap(x,Q):
    return x.pure==Q or x.mark and x.mark[1]==Q


def make(t,i,q,a):
    C=t[i];M=g.line(C,q)
    return Node(q,C,tuple(p.weights(C,q)),t[i+1:_end(t,i+1,q)],
                M.mark if a[q] else None,
                c.pure_top(t,i,q,M) if M.open and a[q] else None,a)


def first(t,st,stack=(),paths=(),after=()):
    i=0
    while i<len(t):
        C=t[i];q=len(stack)
        paths=g.append(paths,C) if paths else g.names.ROOT
        v=make(t,i,q,paths)
        b_test(v,stack,st)
        nxt=g.top_step(t,i,q,False)if paths[q] else t
        A=nxt[i+1:_end(nxt,i+1,q)]
        if nxt!=t:st['top_steps']+=1
        for x,Q,j,_,_ in returns(v,stack):
            if Q<=p.BASE or cap(x,Q):continue
            assert v.key()<=x.key(),('before top',x.x,q,j)
            assert _key(A,q)<=_key(after[x.x],x.x),('after top',x.x,q,j)
            st['top']+=1
            if x.body!=after[x.x]:st['altered']+=1
        after+=(A,)
        stack+=(v,)
        if any(h for _,h in C):
            d=tuple((u,first(h,st,stack,paths,after)) if h else (u,h) for u,h in C)
            if d!=C:nxt=nxt[:i]+(d,)+nxt[i+1:]
        t=nxt;i+=1
    return t


class Local:
    def __init__(self,v):
        self.v=v
        def run(L):
            return g.post(L,False,None,v.path,False) if L else ()
        self.c=tuple((u,run(h)) for u,h in v.c)
        self.cum=tuple(p.weights(self.c,v.x))
        self.raw=run(v.body)
        self.events=[]
        def change(t,i,q,s,new,a,back):
            self.events.append((s,new[1:]))
        self.end=g.local_pass((self.c,)+self.raw,0,v.path,False,change)[1:]
        self.initial=_key(self.raw,v.x)

    def at(self,Q,include=True):
        u=self.raw
        for s,B in self.events:
            if s<Q or s==Q and not include:break
            u=B
        return _key(u,self.v.x)


def pairs(t,base,a,stack=()):
    for i,C in enumerate(t):
        z=base+len(stack)
        a=a if not i and not stack else g.append(a,C)
        v=make(t,i,z,a)
        for j,((u,_),Q) in enumerate(zip(C,v.cum)):
            if Q<=p.BASE:continue
            r=C[j+1][0] if j+1<len(C) else -1
            if u==r:continue
            child=v
            while u>r and u>=base:
                x=stack[u-base]
                if x.tail(Q)==_key((C[j+1:],),z):
                    while child.c[0][0]>u:child=stack[child.c[0][0]-base]
                    assert child.c[0][0]==u
                    fee=p._force(child.c,u,child.x)
                    assert fee>=Q
                    yield x,v,Q,fee
                u=x.send(Q,True)
        stack+=(v,)
        for _,h in C:
            if h:yield from pairs(h,base,a,stack)


def status(t,v,st,last=None):
    for x,z,Q,F in pairs(t,v.x,v.path):
        if cap(x,Q):continue
        if x.x==v.x and (last is None or last>Q):
            kind='ready'
        elif F==Q and x.path[x.x] and all(c.earlier(h,x.x) for h in Q) and g.port(x.c,x.x,Q)is not None:
            continue
        else:
            kind='done' if x.x==v.x else 'inner'
        st[kind]+=1
        assert z.key()<x.key(),(kind,x.x,z.x,Q,F,last)


def check(t,st):
    runs={}
    for z,stack in cells(t):
        a=runs[id(z)]=Local(z)
        for x,Q,j,_,_ in returns(z,stack):
            if Q<=p.BASE or cap(x,Q):continue
            b=runs[id(x)]
            q=a.cum[j]
            assert a.initial<=b.initial,('initial',x.x,z.x,j)
            for s in set(t for r in (a,b) for t,_ in r.events if t>q):
                assert a.at(s)<=b.at(s),('simultaneous',x.x,z.x,j,s)
                st['shared_steps']+=1
            assert a.at(q,False)<=b.at(q,False)
            st['old']+=1
        status((a.c,)+a.raw,z,st)
        for s,U in a.events:
            st['actions']+=1
            status((a.c,)+U,z,st,s)
        if not z.x:assert (a.c,)+a.end==g.post(t)
        st['positions']+=1


def audit(d=2,n=150,seed=934,mode=0,limit=100):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:])or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        try:
            T=first(b,st)
            assert T==g.wave(b,None,False)
            check(T,st)
        except Exception:
            print('input',show_bt(b),flush=True)
            raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
