"""压力测试正三角的候选。有限标准性、反读与两条独立来源的交叉。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .positive_triangle import Triangle,maximum,atom_count,gr,w,bt_standard
from .three import total
from full.four import Four
from . import cold_letters as cold

def entries(y,length,limit=0):
    if len(y)>=length:yield y;return
    n=maximum(y)
    if limit and len(y)==2:n=min(n,limit)
    for z in range(y[-1]+1,n+1):yield from entries(y+(z,),length,limit)

def sample(r,a,d,mode):
    y=(1,a)
    for i in range(d-2):
        k=maximum(y);s=y[-1]
        if k<=s:return
        if mode==0:
            hit=r.choice([s+1,min(s+2,k),k,max(s+1,k-1),r.randint(s+1,k)])
        elif mode==1:hit=r.choice((r.randint(s+1,k),r.randint(s+1,k),k,s+1))
        elif mode==2:hit=r.choice((r.randint(s+1,min(k,s+30)),min(s+int(k**.2)+3,k),k,r.randint(s+1,k)))
        else:
            _,ps=w.packed(y+(1,),False)
            z=ps[-1]
            if not getattr(z,'available',None)or s>10**6:
                f=r.randint(1,k-s)
            else:f=min(max(1,r.choice(z.sums)+r.choice((0,1,2,-1,-2))),k-s)
            hit=s+f
        y+=(hit,)
        yield y

def trial(y,f,st,syntax=1,inverse=1,earlier=0):
    st['n']+=1
    assert atom_count(f)>=len(y)
    if syntax:
        assert w.standard(y) and bt_standard(gr.decode(f))
        st['native']+=1
    if inverse:
        q=Triangle.from_form(f)
        assert q is not None and q.y()==y,(q and q.y(),y,gr.format_compact(f))
        st['inverse']+=1
    if len(y)==4:
        assert Four.from_y(y).form()==f
        st['four']+=1
    if earlier and y<=cold.Y_TOP:
        assert cold.get(False).value(y)==gr.decode(f)
        st['interval']+=1
    return f

def enum(a=3,d=5,b=0,syntax=1,inverse=1,earlier=0):
    st=Counter();old=()
    for y in entries((1,a),d,b):
        try:
            f=Triangle.from_y(y).form()
            assert old<f
            trial(y,f,st,syntax,inverse,earlier)
        except:
            print("bad",y,flush=True);raise
        old=f
    return st

def cuts(D=2,n=3,reverse=0):
    from .terminal_path_checks import gates
    st=Counter()
    for z in gates(D,n):
        t=Triangle(z.table())
        f=t.form()
        assert f==z.form(),z.y()
        trial(z.y(),f,st,False,reverse,False)
    return st

def random(a=5,n=11,N=200,mode=3,seed=76,syntax=5,inverse=15):
    rng=Random(seed);seen={};st=Counter()
    for _ in range(N):
        prev=()
        for y in sample(rng,a,n,mode):
            if y in seen:prev=seen[y];continue
            try:
                q=Triangle.from_y(y)
                f=q.form()
                assert f>prev
                if y[-1]>y[-2]+1:assert Triangle.from_y(y[:-1]+(y[-1]-1,)).form()<f
                if y[-1]<maximum(y[:-1]):assert f<Triangle.from_y(y[:-1]+(y[-1]+1,)).form()
                trial(y,f,st,atom_count(f)<450 and not rng.randrange(syntax),not rng.randrange(inverse),False)
            except:
                print("bad",y,flush=True);raise
            seen[y]=f;prev=f
            if len(f)>1200:break
    p=()
    for y,f in sorted(seen.items()):
        assert f>p,y;p=f
    return st

if __name__=='__main__':
    import sys
    op,*args=sys.argv[1:]
    print({'enum':enum,'cuts':cuts,'random':random}[op](*map(int,args)))
