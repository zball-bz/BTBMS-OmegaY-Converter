"""逐列检查首轮真实直接返回和两账登记重放。"""
from collections import Counter
from low.native_bt import _key, show_bt, parse_bt
from full.embedding import bt_standard
from experimental import graded_letters_caps as g
from experimental import pulse_caps as pc
from experimental import graded_letters_checks as sample
from experimental.move_caps import _end


def direct(f,i,q,st):
    j=i+1;base=q-i;c=f[i]
    W=tuple(pc.weights(c,q))
    last=None
    while j<len(f) and f[j] and f[j][0][0]==q:
        y=j+base;h=f[j];e=_end(f,j+1,y)
        k=next((l for l,(p,_) in enumerate(h) if p<q),len(h))
        s=pc.grade(h[:k],y)
        word=_key(f[j:e],y)
        assert last is None or word<=last,('siblings',q,y)
        last=word
        if all(g.earlier(a,q) for a in s):
            l=next((l for l,v in enumerate(W) if v>s),len(W))
            D=_key((h[k:],),y);T=_key((c[l:],),q)
            assert D<=T,('head',q,y)
            st['head']+=1
            if D==T:
                a=pc._high(f,i+1,q,s,base)
                d=pc._high(f,j+1,y,s,base)
                A=_key(f[i+1:a],q);V=_key(f[j+1:d],y)
                assert V<=A,('body',q,y)
                if V:st['nonempty']+=1
        j=e


def replay(r,q,S,st,read):
    price=pc.BASE;at={}
    for h,v in r.slots:
        if g.wy.degree(h):at[h]=price
        price=g.add(price,v)
    for j,m in enumerate(r.marks):
        calc=at[m.address];upper=g.L(g.wy.degree(m.address))
        assert calc<=m.P<pc.raise_grade(calc,upper),('shadow',q,j)
        st['silent']+=int(calc!=m.P)
        if not m.gamma:continue
        a0={(),pc.price(g.I(q),q),pc.price(g.I(q)*2,q)}
        for d in range(g.wy.degree(m.address)):
            a0.add(g.L(d))
            for x in {0,m.x,q-1}:
                if x>=0:a0.add(g.ref(x,d))
        for a in a0:
            if a>=m.gamma or not g.earlier(a,q):continue
            s=pc.raise_grade(m.P,a)
            y=g.target(s,m.x,m.R,q,q+1)
            z=read(y,q+1,S+(r,))
            b=m._replace(P=s)
            assert z and b in z.marks,('missing',q,j)
            assert z.marks[z.marks.index(b)+1:]==r.marks[j+1:],('rest',q,j)
            assert (z.open,z.grade)==(r.open,r.grade),('total',q,j)
            st['replays']+=1

def regression():
    p='(0)(1^(2,2)(2,2))(2^(3,3)(3,1))(3^(4,1),3,2^(4,4),1^(4))'
    for z in ('(4^(5,5),4,4)(4^(6,6),4,1^(6))(6^(7,7),6,6)',
              '(4^(5,5),4^(5,2))(4^(6,6),4,1^(6))(6^(7,7),6^(7,2))'):
        t=parse_bt(p+z)
        assert bt_standard(t)
        yield t


def run(source):
    old=g.topmark;base=g.read;seen=set();st=Counter()
    def topmark(row,q,t,i):
        direct(t,i,q,st)
        return old(row,q,t,i)
    def read(c,q,S):
        r=base(c,q,S)
        if r and r not in seen:
            seen.add(r)
            replay(r,q,S,st,base)
        return r
    try:
        g.topmark=topmark;g.read=read
        for t in source:
            if not t or not all(t[1:]):continue
            try:
                direct(t,0,0,st)
                b=g.inflate(t)
                g.topmark=old
                assert g.deflate(b)==t
                g.topmark=topmark
            except Exception:
                print('failure',show_bt(t),flush=True)
                raise
            st['input']+=1
    finally:
        g.topmark=old;g.read=base
    return dict(st)


if __name__=='__main__':
    import sys
    mode,*args=sys.argv[1:]
    src=regression() if mode=='regression' else (sample.corpus if mode=='random' else sample.words)(*map(int,args))
    print(run(src))
