"""在 BT 级别 k−1 未出现时，核对所有共同实事件和重新授写的 Y 记录。"""
from __future__ import annotations
from collections import Counter
import sys

from low.native_bt import _word,show_bt
from full import grades as gr, grade_order_y as gy, weak_y as w,template_self as ts
from full.embedding import bt_standard
from experimental import graded_letters as g, graded_static as ph, graded_preledger as pl
from experimental.graded_support import canonical
if __package__:
    from .physical_levels import scale
    from .physical_degree_support import cap,levels
else:
    from physical_levels import scale
    from physical_degree_support import cap,levels


def move_record(t,f):
    r=gy.encode(t,check=False)
    return gy.restore(gy.move(r,f),check=False)


def project(P,a,b):
    """保留到第一件级别落在 [a,b] 的费；只标出同一段，不再比其内容或后文。"""
    for i,u in enumerate(P):
        if a<=cap(u)<=b:return P[:i],True
    return P,False


class Label:
    def __init__(self,k,c):
        self.k=k
        self.c=c
        self.w=k-1
        self.hi=k+c-1

    def __call__(self,d):
        return d+self.c if d>=self.k else d

    def common(self,h):
        return all(not self.k<=d<=self.hi for _,d in w.pairs(h))

    def address(self,h):
        return tuple((a,q,self(d))for a,q,d in h)

    def forest(self,kids):
        return tuple(g.Tree(self.tip(t.tip),self.packet(t.low)) for t in kids)

    def packet(self,P):
        return g.Packet(self.forest(P.kids),move_record(P.v,self) if P.v else ())

    def fee(self,Q):
        j,Z=g.split(Q)
        d=int(Z!=g.EMPTY)
        return g.up(self(j+d)-d,self.packet(Z))

    def fees(self,P):
        return tuple(self.fee(t) for t in P)

    def column(self,c):
        return tuple((x,self.fee(f))for x,f in c)

    def tip(self,t):
        if t.k%2:
            c,h=t.core
            return g.Tip(t.k,(self.column(c),self.forest(h)))
        vals=iter(move_record(tuple(k for k in t.core if type(k)is int),self))
        a=[];old={}
        for z in t.core:
            if type(z)is int:
                j=next(vals);old[z]=j;a.append(j)
            else:
                a.append(g.yy.Weak(old[z.owner],self.packet(z.name)))
        return g.Tip(t.k,tuple(a))

    def log(self,b,up,st):
        out=[]
        active=[]
        a=self.w;end=self.hi if up else self.w
        def cover(P):
            R,cut=project(P,a,end)
            return (R if up else self.fees(R)),cut
        def address(h):
            return h if up else self.address(h)
        def fee(f):
            return f if up else self.fee(f)
        def bills(mark):
            return mark if up else self.fees(mark)
        def signal(n):
            if not n:return None
            h,l,t,q=n
            return (address(h),l if up else self(l),t if up else self(t),q)
        def emit(frame,event,value):
            C=frame.f_code
            if C is g.allocate.__code__:
                m=frame.f_locals
                if event=='call':
                    active.append((m['z'],set()))
                    if up:st['rows']+=1
                elif event=='return' and value is not None:
                    active.pop()
                    A,F,R,N,B=value
                    holds=[]
                    for h,P,top in m['a'].holders[m['z']]:
                        if up and not self.common(h):
                            assert cover(P)[1] and cap(top)<=self.hi
                            st['hidden_holder']+=1
                            continue
                        holds.append((address(h),cover(P),fee(top)))
                    if up:
                        st['nominal']+=N is not None
                        st['bridge']+=B is not None
                    out.append(('result',m['z'],R if up else self.column(R),signal(N),signal(B),tuple(holds)))
            elif C.co_name=='record' and event in ('call','return') and frame.f_back.f_code is g.allocate.__code__:
                v=frame.f_locals
                h=v['h']; mark=v['mark'];P=frame.f_back.f_locals['bill0']
                Q=cover(P)
                if up and not self.common(h):
                    assert Q[1] and all(cap(f)<=end for f in mark)
                    if event=='call':
                        st['hidden']+=1
                        st['hidden_deep']+=len(h)>2
                        J=()
                        for u,d in w.pairs(h):
                            if self.k<=d<=end:
                                assert w.extend(J,u,a) in active[-1][1]
                                break
                            J=w.extend(J,u,d)
                    return
                if event=='call':
                    if up:
                        st['events']+=1
                        st['masked']+=Q[1]
                        active[-1][1].add(h)
                out.append((event,address(h),bills(mark),Q))
            elif event=='return' and C is g.grant.__code__:
                m=frame.f_locals; h=m['h']
                if up:
                    assert self.common(h)
                    st['grant']+=1
                    st['override']+=frame.f_back.f_code is g.put_y.__code__
                out.append(('grant',m['q'],address(h)))
            elif event=='call' and C is g.emit_shared.__code__:
                m=frame.f_locals
                if up:st['shared']+=1
                out.append(('shared',m['i'],address(m['h']),fee(m['price'])))
            elif event=='return' and C is w._save.__code__ and frame.f_back.f_code is g.render.__code__:
                m=frame.f_back.f_locals; Y=m['y'];v=m['j'];q=m['q']
                assert min(Y[q+1:v+1])>=value,('threshold',q,v,value,Y)
                u=Y[v+1] if v+1<len(Y) else m['nextitem'][0] if m['nextitem'] else -1
                if up:
                    st['late']+=1
                    st['external']+=v+1==len(Y) and bool(m['nextitem'])
                    st['late_equal']+=u==value
                    st['late_lower']+=u<value
                    st['late_higher']+=u>value
                    z=w._read(m['prof'][:v+1],value)
                    assert gy.records(z)==((q,m['h']),),('single',q,v,m['h'],value,z)

                out.append(('late',q,v,address(m['h']),(u>value)-(u<value)))
        prior=sys.getprofile()
        sys.setprofile(emit)
        try:
            h=g.ywrite(b)
        finally:
            sys.setprofile(prior)
        return h,out


def verify(B,k,c,st):
    v=Label(k,c)
    assert k>=3 and k-1 not in levels(B)
    Z=gr.encode(B,check=False)
    F={a:v(a) for a in levels(B)}
    B1=gr.decode(scale(Z,F))
    mover=g.get(True,False)
    def translate(t):
        h=g._encode(t)
        m=len(ts.leaves(True,h))
        T=ph.inflate(t)
        return tuple(mover.tree(i,m)for i in g.bread(g._encode(T)))
    try:
        U,V=translate(B),translate(B1)
        assert v.forest(U)==V,('tree',U,V)
        h,A=v.log(U,False,st)
        h1,D=v.log(V,True,st)
        if A!=D:
            i=next((i for i,(x,y)in enumerate(zip(A,D))if x!=y),min(len(A),len(D)))
            raise ArithmeticError('order',i,A[max(0,i-1):i+2],D[max(0,i-1):i+2])
        assert gy.move(gy.encode((1,2)+h,check=False),v)==gy.encode((1,2)+h1,check=False),('records',h,h1)
        st['pairs']+=1
        st['active_k']+=k in gy.slots(gy.encode((1,2)+h,check=False))
    except Exception:
        print('failed',k,c,show_bt(B),flush=True)
        raise


def family(d,n,seed,mode):
    if mode==5:
        for t in family(d,n,seed,6):
            for j in range(3,6):
                b=t+(((0,()),)*j,)
                if bt_standard(b):yield b
    elif mode==6:
        from experimental.graded_pending import Context
        for v in range(1,d+1):
            for k in range(2,n+2):
                for r in range(v):
                    for up in range(1+(r>0)):
                        a=Context((k,)*v,(1,)*v,r,bool(up))
                        _,b=a.pair()
                        yield b
    elif mode==7:
        from experimental.graded_turn import term
        for j in range(2,d+1):
            for e in range(1,j):
                for q in range(1,n+1):
                    for r in range(1,3):
                        yield term(j,q,e,r)
    elif mode==8:
        from experimental.bridge_audit import heads
        for y in heads(d,n,seed,14):
            h=canonical(False,y)
            yield g._decode(g.get(False,False).head(h))
    elif mode==9:
        from experimental.graded_scope_later import table
        for x in range(2,d+1):
            for j in range(1,n+1):
                for z in (0,1):
                    b=table(x,j,bool(z))
                    if bt_standard(b):yield b
    else:
        yield from pl.cases(d,n,seed,mode)


def audit(d=2,n=80,seed=678,mode=0,lim=32,c=1):
    st=Counter()
    for t in family(d,n,seed,mode):
        if not t or not all(t[1:]) or len(tuple(_word(t)))>lim:continue
        if any(C in (g.bare(0),g.bare(0,0)) for C in t[1:]):continue
        h=canonical(True,g._encode(t))
        if not ts.stable(True,h):continue
        b=g._decode(h);S=sorted(levels(b))
        if len(S)<3:continue
        for a in S[2:]:
            F={j:j+int(j>=a)for j in S}
            u=gr.decode(scale(gr.encode(b,check=False),F))
            verify(u,a+1,c,st)
    return dict(st)


def inverse(code,*,check=True,info=None):
    """BT→Y，一次把相邻已用级别的差压到 2。只重写记录并恢复其它格。"""
    from experimental import grade_gap as gap
    labels,cuts=gap.pack(gap.b_levels(code),lambda _:2)
    short=gap.move_bt(code,labels.__getitem__) if cuts else code
    b=gr.decode(short,check=True)
    y=g.invert(b,check=check)
    changes=tuple((C.after,C.size) for C in cuts)
    if info is not None:info.update(short_bt=short,short_y=y,changes=changes)
    if not changes:return y
    return gy.rename(y,gap.expand(changes),check=check)


def sharp():
    from experimental import grade_gap as gap
    if __package__:
        from .physical_degree_support import THREE
    else:
        from physical_degree_support import THREE
    b=gr.encode(g.predict(THREE))
    t=gap.move_bt(b,lambda i:i-2*(i>=4))
    y=g.invert(gr.decode(t))
    assert set(gy.slots(gy.encode(y)))=={0,1,2,4,5}
    assert set(gy.slots(gy.encode(THREE)))=={0,1,2,4,6,7}
    assert gy.rename(y,lambda i:i+2*(i>=2))!=THREE
    info={}
    assert inverse(b,info=info)==THREE
    return y,info['short_y']


def spread(d=2,n=80,seed=37,mode=0,lim=23,gap=19):
    from experimental import grade_gap as gg
    if __package__:
        from .physical_degree_support import inverse as first
    else:
        from physical_degree_support import inverse as first
    st=Counter()
    for t in pl.cases(d,n,seed,mode):
        if not t or not bt_standard(t) or len(tuple(_word(t)))>lim:continue
        S=sorted(levels(t)); F={0:0,1:1}
        for i,a in enumerate(S[2:],1):F[a]=a+i*gap
        z=scale(gr.encode(t),F)
        data={}
        try:
            y=inverse(z,check=False,info=data)
            assert first(z,check=False)==y
            assert gg.predict(y,check=False)==z
            assert w.standard(y)
            assert len(y)==len(data['short_y'])
            st['pairs']+=1
            st['cut']+=bool(data['changes'])
            st['records']+=len(data['changes'])
            st['max_y']=max(st['max_y'],len(y))
            st['max_width']=max(st['max_width'],len(gy.slots(gy.encode(y))))
        except Exception:
            print('failed',show_bt(t),gg.format_bt(z),flush=True)
            raise
    return dict(st)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='sharp':print(sharp())
    elif len(sys.argv)>1 and sys.argv[1]=='spread':print(spread(*map(int,sys.argv[2:])))
    else:print(audit(*map(int,sys.argv[1:])))
