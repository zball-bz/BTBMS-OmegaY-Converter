"""在实际的根处，比较一次清单、每步重收清单、两表清单合并与反向清单。"""
from __future__ import annotations

from collections import Counter
from low.native_bt import _word,show_bt
from experimental.move_caps import _end
from experimental import graded_preledger as source, graded_static as g, graded_letters_caps as c,pulse_caps as p
from full.embedding import bt_standard


def traced(t,x):
    """只收自身严格两裸查询路径回到 x 的列。"""
    seen=set()
    def walk(t,k,a):
        for z,C in enumerate(t,k):
            credit=tuple(p.weights(C,z))
            m=next((m for (m,_),W in zip(C,credit) if W>p.BASE),None)
            if m in a:
                a.add(z)
                for W in credit:
                    if W>p.BASE and all(c.earlier(f,x) for f in W):seen.add(W)
                    d,u=c.split(W[-1])
                    if u and len(u[0])>1:
                        T=p.raise_grade(W[:-1],c.L(d+1))
                        if all(c.earlier(f,x)for f in T):seen.add(T)
            for _,h in C:
                if h:walk(h,z+1,a.copy())
    walk(t[1:],x+1,{x})
    return seen


def still(S,t,back):
    return {s for s in S if (s>t if back else s<t)}


def witness(d=2):
    if __package__:from .physical_old_nominal import terms
    else:from physical_old_nominal import terms
    b=terms(d,0,1,1)[0]
    h=b[1][0][1]+(((1,()),(0,c.K(2+d,0)),(0,())),)
    z=b[:1]+(((0,h),),)+b[2:]
    assert bt_standard(z)
    return z


def local(t,a,back,st):
    x=len(a)-1
    todo=g.local_list(t,0,x)
    work=t;last=None;events=[]
    live=traced(t,x)
    assert live<=todo
    st['saved']+=len(todo-live)
    while True:
        pending=g.local_list(work,0,x)
        if last is not None:
            pending={s for s in pending if (s>last if back else s<last)}
        st['extra']+=len(pending-todo)
        for s in sorted(pending,reverse=not back):
            after=g.act(work,0,x,s,a,back)
            if after==work:continue
            assert s in todo,('missing',x,s,show_bt(work))
            assert (after>work)==back
            assert s in live
            lower=traced(after,x)
            assert s in lower
            assert still(lower,s,back)<=live,('more live',s,back,show_bt(work),show_bt(after))
            live=lower
            work=after;last=s;events.append(s)
            break
        else:break
        assert len(events)<=len(todo)
    out=[]
    def changed(old,i,q,s,new,a,back):
        out.append(s)
    assert g.local_pass(t,0,a,back,changed)==work and out==events
    st['steps']+=len(events)
    st['max_steps']=max(len(events),st['max_steps'])
    return work,tuple(events)


def visit(t,st,groups,stack=(),a=()):
    i=0
    while i<len(t):
        C=t[i];x=len(stack)
        a=g.append(a,C) if a else g.names.ROOT
        if a[x]:
            v=t[i:_end(t,i+1,x)]
            u,events=local(v,a,True,st)
            again,history=local(u,a,False,st)
            assert v==again and history==events[::-1]
            st['different']+=g.local_list(u,0,x)!=g.local_list(v,0,x)
            st['roots']+=1
            groups.setdefault((stack+(C,),a),{})[v]=u
            t=t[:i]+u+g._copy(t[i+len(v):],x+len(v),len(u)-len(v))
        stack+=(C,)
        if any(H for _,H in C):
            c2=tuple((p,visit(H,st,groups,stack,a)) if H else (p,H) for p,H in C)
            t=t[:i]+(c2,)+t[i+1:]
        i+=1
    return t


def pair(A,B,a,back,st):
    x=len(a)-1
    S=g.local_list(A,0,x);T=g.local_list(B,0,x)
    assert A<B
    if S!=T:st['diff_pair']+=1
    for s in sorted(S|T,reverse=not back):
        C=g.act(A,0,x,s,a,back)
        D=g.act(B,0,x,s,a,back)
        if s not in S:assert C==A
        if s not in T:assert D==B
        assert C<D,('reverse order',x,s,back,show_bt(A),show_bt(B))
        if (C==A)!=(D==B):st['one_step']+=1
        if (C!=A) and (D!=B):st['two_steps']+=1
        A=C;B=D
    return A,B


def compare(groups,st):
    for (_,a),ladder in groups.items():
        prev=None
        for A,C in sorted(ladder.items()):
            if prev:
                B,D=prev
                assert pair(B,A,a,True,st)==(D,C)
                assert pair(D,C,a,False,st)==(B,A)
                st['pairs']+=1
            prev=A,C


def audit(d=2,n=160,seed=943,mode=0,limit=80):
    st=Counter();groups={}
    from itertools import chain
    for b in chain((witness(),),source.cases(d,n,seed,mode)):
        if not b or not all(b[1:]) or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        u=g.upper(b)
        if len(tuple(_word(u)))>230:continue
        try:
            assert visit(u,st,groups)==g.post(u,True)
        except Exception:
            print('failed',show_bt(b),show_bt(u),flush=True);raise
        st['words']+=1
        if not st['words']%120:
            compare(groups,st);groups.clear()
    compare(groups,st)
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
