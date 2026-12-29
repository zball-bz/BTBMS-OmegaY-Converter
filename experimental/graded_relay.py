"""在实际较高门前，另造一个较低匹配者，检验同根操作与复制的次序。"""
from collections import Counter
from low.native_bt import _copy, show_bt
from experimental import graded_letters_caps as g
from experimental import pulse_caps as pc
from experimental.graded_transport import Gate
from experimental import graded_letters_checks as sample


def shadow(row,key):
    h=key[-1]
    for m in row.marks:
        if h<m.gamma and pc.raise_grade(m.P,h)==key:
            return m.R
    if row.open and pc.raise_grade(row.grade,h)==key:
        return ()


def trial(u,op,st):
    q=u.u;S=u.stack;theta=u.fee;x=u.x;R=u.response
    A,W=u.parts()
    if not A:return
    cut=g.through(A,q,theta,S)
    D=lambda V:g.locals_top(V,S,True,q)
    raw=D(A)
    if cut!=A:
        st['moving']+=1
        if theta[-1]:
            assert D(cut)==g.cutthrough(raw,q,theta),('positive',q,theta)
            st['positive']+=1
    i=u.pos;t=u.forest
    all_high=t[i+1:pc._high(t,i+1,q,(),q-i)]
    groups={pc._force(c,q,z) for z,c in enumerate(all_high,q+1) if c[0][0]==q}
    r=S[-1]
    for h in ((),pc.price(g.I(q),q),g.L(1),g.L(2),g.L(3)):
        if r.open:groups.add(pc.raise_grade(r.grade,h))
        for m in r.marks:
            if h<m.gamma:groups.add(pc.raise_grade(m.P,h))
    for e in groups:
        if not e or pc.key(e)>=pc.key(theta) or e>=theta:continue
        if not all(g.earlier(h,q) for h in e):continue
        B=shadow(r,e)
        if B is None:continue
        z=q+1
        root=g.target(e,q,B,q,z)
        SS=S+(g.read(root,z,S),)
        assert SS[-1] and shadow(SS[-1],theta)==R,('marker',q,e,theta)
        st['pair']+=1
        V=all_high[:pc._high(all_high,0,q,e,q+1)]
        Y=lambda U:g.locals_top(U,SS,True,q)
        shift=lambda U:_copy(U,q,1)
        lift=lambda U:g.locals_top(shift(D(U)),SS,False,q)
        L=lift(V)
        if L!=shift(V):st['nontrivial']+=1
        pref=g.through(L[:pc._high(L,0,z,theta,z+1)],z,theta,SS)
        assert Y(pref)==shift(D(cut)),('protected prefix',q,e,theta)
        if not theta[-1]:st['bare']+=1
        before=op((t[i],)+V,0,q,x,theta,R,False,True,False,S)[1:]
        target=op((root,)+L,0,z,x,theta,R,False,True,False,SS)[1:]
        assert Y(target)==shift(D(before)),('relay',q,e,theta)
        assert target==lift(before),('reopened',q,e,theta)


def run(src):
    st=Counter();op=g.process
    def hook(t,i,q,x,s,R,force,protected,back,stack=()):
        if protected and not back:
            trial(Gate(t,i,q,x,s,R,stack),op,st)
        return op(t,i,q,x,s,R,force,protected,back,stack)
    g.process=hook
    try:
        for t in src:
            if not t or not all(t[1:]):continue
            try:g.inflate(t)
            except Exception:
                print('failure',show_bt(t),flush=True)
                raise
            st['items']+=1
    finally:g.process=op
    return dict(st)


if __name__=='__main__':
    import sys
    mode,*args=sys.argv[1:]
    print(run((sample.corpus if mode=='random' else sample.words)(*map(int,args))))
