"""按每层最初序号给取回部分重号，检验同胞颜色、最低链、每次恢复及各层实宽度。"""
from __future__ import annotations
from collections import Counter
from low.native_bt import _copy,_word,show_bt
from experimental import graded_static as g,pulse_caps as p,graded_letters_caps as c
from experimental.move_caps import _first,_end
from experimental.graded_preledger import cases
from full.embedding import bt_standard


def size(t):
    n=len(t);m=1;d=0
    for row in t:
        m=max(m,len(row))
        for _,h in row:
            if h:
                a,b,k=size(h)
                n=max(n,a);m=max(m,b);d=max(d,k+1)
    return n,m,d


def tree(t,base,labels,n,m,st):
    assert len(t)==len(labels)
    direct=set()
    kids=Counter()
    for i,C in enumerate(t):
        col,l=labels[i]
        assert len(C)<=m and col<n and l<m
        u=C[0][0] if C else -1
        assert (u,col,l) not in direct,('same pair',i,u,col,l)
        direct.add((u,col,l))
        if u<base:continue
        kids[u]+=1
        a,b=labels[u-base]
        assert (l and a==col and l==b+1) or (not l and not b and a<col),('color',i,u,col,l,a,b)
    for i,(a,l) in enumerate(labels):
        if l:
            f=t[i][0][0]
            assert kids[f]==1
            old=g.line(t[f-base],f)
            assert old.mark and old.mark[2]
            u,cost,R=old.mark
            assert t[i]==c.target(cost,u,R,f,base+i,True),('not minimum',base+i)
    actual=sum(not k for _,k in labels)
    assert actual < (1<<n) and len(t)<=m*actual
    st['largest_w']=max(st['largest_w'],len(t))
    st['largest_tail']=max(st['largest_tail'],max((k for _,k in labels),default=0))
    st['observed']+=1


def post(t,limits,st,path=()):
    n0,m,d=limits
    base=len(path);n=len(t)
    assert n<=n0+m-1
    if n>n0:st['extended_input']+=1
    labels=[(u,0) for u in range(n)]
    i=0
    while i<len(t):
        q=base+i;C=t[i]
        path=g.append(path,C) if q else g.names.ROOT
        last=labels[i][0]
        def move(old,j,x,s,new,a,back):
            nonlocal last
            head=p._high(old,j+1,x,s,x-j)
            u=x+head-j
            k=p._high(old,head+1,u,s,x-j)
            V=_copy(old[head+1:k],u,x+1-u)
            raw,_=_first(V,x)
            H=g.close(raw,a)
            end=_end(old,k,u)
            cut=end if g.intro(H,x,s,g.port(old[j],x,s),u,a)==old[head:end] else head
            assert labels[head][1]==0 and labels[head][0]>last,('selection',last,labels[head])
            last=labels[head][0]
            frag=labels[head+1:head+1+len(raw)]
            if len(H)>len(raw):
                assert frag and frag[-1][1]==0
                st['new_chains']+=1
                frag.extend((frag[-1][0],h) for h in range(1,len(H)-len(raw)+1))
            labels[j+1:cut]=frag
            tree(new,base,labels,n,m,st)
            st['steps']+=1
        t=g.local_pass(t,i,path,True,move)
        if any(h for _,h in C):
            d0=tuple((u,post(h,limits,st,path)) if h else (u,h) for u,h in C)
            t=t[:i]+(d0,)+t[i+1:]
        i+=1
    return t


def top(t,limits,st,path=()):
    base=len(path);n=len(t)
    labels=[(u,0) for u in range(n)];m=limits[1]
    out=[]
    for i,C in enumerate(t):
        path=g.append(path,C) if i+base else g.names.ROOT
        out.append(tuple((u,top(h,limits,st,path)) if h else (u,h) for u,h in C))
    t=tuple(out)
    for i in range(n-1,-1,-1):
        x=base+i
        if not path[x]:continue
        z=g.top_step(t,i,x,True)
        if z==t:continue
        r=g.line(t[i],x)
        b=r.mark[1] if r.mark else c.pure_top(t,i,x,r)
        j=i+1;u=x+1;k=p._high(t,j+1,u,b,base)
        h,_=_first(t[j+1:k],x)
        delta=len(z)-len(t)
        lhs=labels[j+1:j+1+len(h)]
        end=j+len(h)-delta
        assert end==j or end==_end(t,j+1,u)
        labels[j:end]=lhs
        tree(z,base,labels,n,1 if m==1 else m,st);st['top_steps']+=1
        t=z
    return t


def low(t,limits,st,path=g.names.ROOT):
    base=len(path);n=len(t);labels=[(u,0) for u in range(n)]
    i=0;out=[]
    while i<len(t):
        x=base+i;C=t[i];path=g.append(path,C)
        if path[x] and C[0][1]:
            q=C[0][0]
            force=g.low_gate(C,x,t[q-base] if q else ())
            if force is not None:
                z=c.wrap(t,i,x,C,force,True)
                if z!=t:
                    j=i+1;u=x+1;k=p._high(t,j+1,u,p.SINGLE,base)
                    end=k if _end(t,k,u)==k else j
                    labels[j:end]=labels[j+1:k]
                    tree(z,base,labels,n,limits[1],st)
                    st['low_steps']+=1
                    t=z
        out.append(tuple((u,low(h,limits,st,path))if h else (u,h)for u,h in C))
        i+=1
    return tuple(out)


def inspect(B,st):
    W=g.inflate(B)
    u=((),)+low(W[1:],size(W),st)
    assert u==((),)+g.low(W[1:],True)
    T=post(u,size(u),st)
    assert T==g.post(u,True)
    assert top(T,size(T),st)==B
    for v,w in [(W,u),(u,T),(T,B)]:
        assert all(x<=y for x,y in zip(size(w)[1:],size(v)[1:]))
    st['words']+=1


def audit(d=2,n=105,seed=738,mode=0,limit=80):
    st=Counter()
    for b in cases(d,n,seed,mode):
        if not b or not all(b[1:]) or not bt_standard(b) or len(tuple(_word(b)))>limit:continue
        try:inspect(b,st)
        except Exception:
            print('failed',show_bt(b),flush=True)
            raise
    return dict(st)


if __name__=='__main__':
    import sys
    print(audit(*map(int,sys.argv[1:])))
