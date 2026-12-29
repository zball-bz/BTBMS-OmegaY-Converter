"""每个逆门办理后重读整个取回体及各层实际余列，逐项检查所有触界及末路。"""
from __future__ import annotations
from collections import Counter
from low.native_bt import _word, _prefix, _key, _copy, show_bt
from experimental import graded_static as g, graded_letters_caps as c, pulse_caps as p
from experimental.move_caps import _first, _end
from experimental.graded_preledger import cases
from full.embedding import bt_standard
if __package__:
    from .physical_reverse_checks import Node, cells, b_test, check_root, returns, scan
    from .physical_paid_return import allowance
else:
    from physical_reverse_checks import Node, cells, b_test, check_root, returns, scan
    from physical_paid_return import allowance


def contacts(A,x,s,path,st):
    """逐个检查所有命中，不在第一次命中处退出。"""
    d,r=c.split(s[-1])
    alt=d>0 and not r
    end=c.ref(x,d-1) if alt else s[-1]
    low=s[:-1]+(end,)
    count=0;found=0
    def walk(f,k,active,tail=True,depth=0):
        nonlocal count,found
        for i,C in enumerate(f):
            z=k+i
            done=False
            for j,((u,h),D) in enumerate(zip(C,p.weights(C,z))):
                count+=1
                if k==x+1 and C[0][0]==x:
                    assert D!=s,('through root',x,z,j,s,show_bt(A))
                last=tail and j+1==len(C)
                if h:walk(h,z+1,active.copy(),last,depth+1)
                if u not in active:continue
                if D>s:done=True
                if low<=D<=s:
                    assert D==low and p.price(h,z)==end,('not minimum',x,z,j)
                    assert last,('not final slot',x,z,j)
                    t=_prefix(A,count)
                    assert g.close(t,path)==A,('not forced',x,z,j,show_bt(A),show_bt(t))
                    found+=1
                    st['all_hits']+=1
                    if alt:st['pure_hits']+=1
                    if depth:st['inner_hits']+=1
                    if t!=A:st['forced_hits']+=1
            if done:active.add(z)
    walk(A,x+1,{x})
    if found>1:
        st['repeated_hits']+=1
        st['max_hits']=max(st['max_hits'],found)


def at_root(v,st,cut=()):
    if not v.path[v.x]:return
    check_root(v,st,True)
    x=v.x;t=(v.c,)+v.body
    for s in g.local_list(t,0,x):
        R=g.port(v.c,x,s)
        if R is None or s==v.pure:continue
        j=p._high(t,1,x,s,x)
        A=t[1:j]
        if s>cut:
            st['future']+=1
            assert g.cover(A,x,s,v.path)==A,('unfixed',x,s)
            if A:contacts(A,x,s,v.path,st)
        if j==len(t) or t[j]!=c.target(s,x,R,x,x+j):continue
        k=p._high(t,j+1,x+j,s,x)
        V=_copy(t[j+1:k],x+j,1-j)
        if s<=cut:
            assert V<=_copy(A,x,1),('changed-old',x,s)
            st['resolved']+=1
            continue
        raw,hit=_first(V,x)
        a=g.close(raw,v.path)
        X=g.cover(a,x,s,v.path)
        assert X<=A,('project',x,s)
        assert X==g.close(_first(c.cutthrough(V,x+1,s),x)[0],v.path)
        st['pending']+=1
        if R:st['nominal_pending']+=1
        if hit:
            st['old_pending']+=1
            if R:st['nominal_old_pending']+=1
            if raw!=a:st['old_repaired']+=1
        if a>A and cut:st['additional']+=1


def state(U,base,st,anc,paths,s):
    x=base;row=U[0]
    cur=g.line(row,x)
    v=Node(x,row,tuple(p.weights(row,x)),U[1:],
           cur.mark if paths[x] else None,
           c.pure_top(U,0,x,cur) if paths[x] and cur.open else None,paths)
    at_root(v,st,s)
    # 本根原列不变。进入其下每个真实位置，在原始实栈上检查所有未办手续。
    for z,S in cells(v.body,anc+(v,),paths):
        b_test(z,S,st)
        at_root(z,st)
        for u,Q,j,late,needed in returns(z,S):
            if u.x<x or not needed or (not u.x and Q<=p.BASE):continue
            if u.mark and u.mark[1]==Q or u.pure==Q:continue
            if (u.x!=x or Q>s) and allowance(u,Q):continue
            assert z.key()<u.key(),('new K',x,s,u.x,z.x,j)
            st['new_returns']+=1
    st['inspected_atoms']+=len(tuple(_word(U)))


def visit(t,st,anc=(),paths=()):
    i=0
    while i<len(t):
        row=t[i];q=len(anc)
        paths=g.append(paths,row) if paths else g.names.ROOT
        cur=g.line(row,q)
        v=Node(q,row,tuple(p.weights(row,q)),t[i+1:_end(t,i+1,q)],
               cur.mark if paths[q] else None,
               c.pure_top(t,i,q,cur) if paths[q] and cur.open else None,paths)
        b_test(v,anc,st)
        at_root(v,st)
        def change(old,ii,x,s,new,a,back):
            R=g.port(old[ii],x,s)
            j=p._high(old,ii+1,x,s,x-ii)
            z=x+j-ii
            k=p._high(old,j+1,z,s,x-ii)
            V=_copy(old[j+1:k],z,x+1-z)
            raw,hit=_first(V,x)
            if hit:
                st['old_moves']+=1
                H=next(l for l,slot,payer in _word(V) if payer==x)
                if H>=2:st['old_inside']+=1
                if R:
                    st['nominal_old_move']+=1
                    if H>=2:st['nominal_old_inside']+=1
                if raw!=g.close(raw,a):st['old_move_repair']+=1
            if R:st['nominal_moves']+=1
            T=new[ii:_end(new,ii+1,x)]
            state(T,x,st,anc,a,s)
            st['moves']+=1
        t=g.local_pass(t,i,paths,True,change)
        anc+=(v,)
        if any(h for _,h in row):
            C=tuple((u,visit(h,st,anc,paths)) if h else (u,h) for u,h in row)
            t=t[:i]+(C,)+t[i+1:]
        i+=1
    return t


def audit(d=2,n=100,seed=517,mode=0,limit=80):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        u=g.upper(b)
        try:
            a=visit(u,st)
            assert a==g.post(u,True)
            scan(a,Counter(),'top')
            assert g.wave(a,None,True)==b
        except Exception:
            print('failed',show_bt(b),show_bt(u),flush=True)
            raise
        st['words']+=1
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
