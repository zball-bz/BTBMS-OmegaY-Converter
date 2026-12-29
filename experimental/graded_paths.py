"""逐轮复核真实查询、同出口余列弱序、首列上限和未满口。"""
from collections import Counter
from low.native_bt import _key,show_bt
from experimental import graded_letters_caps as g, pulse_caps as pc
from experimental import graded_letters_checks as sample
from experimental import graded_seal


def visit(t,st,S=(),columns=()):
    prev={}
    for i,c in enumerate(t):
        x=len(S)
        weights=tuple(pc.weights(c,x))
        for j,((p,h),w) in enumerate(zip(c,weights)):
            if j:assert c[j-1]>=(p,h),('column',x,j)
            if S[p] and not S[p].open:
                m=S[p].marks[-1];cap=pc.raise_grade(m.P,m.gamma)
                assert w<=cap,('ceiling',x,p,j)
                st['capped']+=1
            if j+1==len(c):continue
            dest=c[j+1][0];u=p
            if u==dest:continue
            st['request']+=1
            if w==pc.SINGLE:st['one']+=1
            while True:
                d,values=columns[u]
                k=next((k for k,m in enumerate(values) if m>w),len(d))
                assert k<len(d) and d[k][0]>=dest,('path',x,j,p,dest,u)
                if d[k][0]==dest:
                    A=_key((c[j+1:],),x)
                    B=_key((d[k:],),u)
                    assert A<=B,('reply',x,j,p,dest,u)
                    st['equal']+=int(A==B)
                    break
                u=d[k][0]
        if c:
            a=c[0][0]
            if a in prev:assert _key((c,),x)<=prev[a],('sibling',x,a)
            prev[a]=_key((c,),x)
        r=g.read(c,x,S) if c else g.ROOT
        S+=(r,);columns+=((c,weights),)
        if r and not r.open:
            m=r.marks[-1]
            if len(m.R)>1:
                s=pc.raise_grade(m.P,m.gamma)
                lo=g.target(s,m.x,m.R[1:],x,x+1,True)
                hi=g.target(s,m.x,m.R[1:],x,x+1)
                assert i+1<len(t)and lo<=t[i+1]<=hi,('minimum',x)
                st['mandatory']+=1
        for _,h in c:
            if h:visit(h,st,S,columns)


def audit(src):
    st=Counter();seals=Counter()
    def step(t,H,v):
        visit(v,st)
        st['rounds']+=1
    for t in src:
        if not t or not all(t[1:]):continue
        try:
            c=g.outer(t,False)
            b=((),)+g.top(c[1:],(g.ROOT,),False)
            visit(b,st)
            v=g.orders(b,False,branches=True,trace=step)
            graded_seal.inspect(v,seals)
        except Exception:
            print('failure',show_bt(t),flush=True)
            raise
        st['inputs']+=1
    return dict(st),dict(seals)


if __name__=='__main__':
    import sys
    mode,*args=sys.argv[1:]
    src=(sample.corpus if mode=='random' else sample.words)(*map(int,args))
    print(audit(src))
