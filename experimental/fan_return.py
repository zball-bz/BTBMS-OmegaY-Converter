"""同根地址表降低根分量。这里只收主根控制及无需重复较低后体的可证端点。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from full import raw_steps as raw
try:
    from experimental.fan import Fan,Pack,samples,gr,w,plus,prefix,col,bare,L,opt,K,parse_fee,zero,letter,follow
except ModuleNotFoundError:
    from fan import Fan,Pack,samples,gr,w,plus,prefix,col,bare,L,opt,K,parse_fee,zero,letter,follow


def jj(t,x):
    if not t:return bare
    return t-1,(((x,bare),),)


def bill(W,p,x):
    return tuple((p,(d,(((x,bare),(r,bare)),)if r>=0 else ()))for d,r in W)


@dataclass(frozen=True)
class Return:
    v:Fan
    i:int

    def __post_init__(self):
        if type(self.i)is not int or not self.h<=self.i<=self.v.d+1:raise ValueError("根要求越界")
        if self.case=="body" or self.case=="bare"and self.v.m>1:
            raise ValueError("另有较低后体或空边同胞，不在本模块内")

    @property
    def d(self):return self.v.d

    @property
    def h(self):return self.v.parts[0].j-int(bool(self.v.parts[0].tail))

    @property
    def a(self):return self.v.data[1][1]

    @property
    def k(self):return w.degree(self.a)

    @property
    def c(self):return max(i for i,a in enumerate(self.v.data[1])if a==self.a)

    @property
    def yroot(self):return self.v.ends[self.c]

    @property
    def case(self):
        if self.i>self.h:return 'plus'
        if self.c<self.v.m:return 'body'
        if self.a==plus((),0,0):return 'bare'
        if self.k:return 'rise'
        return 'copy'

    def table(self):
        a=self.v.table()
        return a[:-1]+((plus((),0,self.i),)+a[-1][1:],)

    def y(self):return w.decode(self.table())

    def form(self):
        v=self.v
        b=v.form()
        if self.case=='plus':
            if self.i==v.d+1:return b
            p=tuple((g,x)for g,x in b[-1]if g)
            if self.i>self.h+1:p+=((0,(self.i-1,())),)
            return b[:-1]+(p+((0,bare),),)
        if self.case=='bare':return ((),((0,jj(v.d+1,1)),),((1,bare),))
        E=v.fees[0]
        if self.c==1 and v.top:
            if self.k:return ((),bill(E[:-1],0,1)+((0,jj(self.k,1)),))
            return ((),bill(E,0,1),bill(E,1,2))
        W=E[:-1]
        if self.k and self.c>1:W+=K(self.k-1,self.c-1)
        return b[:-1]+(bill(W,self.c,self.c+1)+((self.c,jj(self.k,self.c+1)),),)

    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def active(self,n):
        """在非根控制点取第 n 条正支。返回 Y、BT 实际代表。"""
        if self.case not in ('copy','rise')or not n>0:raise ValueError("需取复制型或正次数型的正支")
        first=self.v.parts[0]
        if self.case=='rise':
            if self.c==1:stem=first.stem;tail=first.tail[:-1];base=()
            else:
                stem=tuple((r,j)for _,r,j in self.a[:-1])
                tail=()
                base=self.v.parts[:-1]
            v=Fan(self.v.d,base+(Pack(stem,tail+(self.k-1,)*n),))
        else:
            if self.c==1:
                if first.width==1:
                    base=()
                    u=Pack(((0,self.h),))
                else:
                    base=(Pack(first.stem,first.tail[:-1]),)
                    u=Pack(first.stem+((1,first.tail[-2]),))
            elif first.width==1:
                base=self.v.parts[:-1]
                u=Pack(((0,self.h),))
            else:
                # 共同前段最后为整组的次末自付号，向后只重复其原价。
                return w.decode(raw.step(self.table(),n)),gr.decode(gr.step(self.form(),n))
            v=Fan(self.v.d,base+(u,)*n)
        return v.y(),v.bt()
    def label(self):return self.v.label()+'='+str(self.i)

    @classmethod
    def parse(cls,s):
        a,i=s.split('=')
        return cls(Fan.parse(a),int(i))

    @classmethod
    def read_table(cls,t):
        if len(t)<3 or not t[-1]or not t[-1][0]:return None
        u=t[:-1]+((t[1][0],)+t[-1][1:],)
        v=Fan.read_table(u)
        if v is None:return None
        try:q=cls(v,w.degree(t[-1][0]))
        except ValueError:return None
        return q if q.table()==t else None


    @classmethod
    def read_form(cls,f):
        if len(f)<2 or f[0]or not f[1]:return None
        d=f[1][0][1][0]
        head=1+int(d>0)
        m=len(f)-2
        tested=set()
        def candidates():
            if m==0:
                if len(f[1])>head+1:yield (Pack(((0,d+1),),tuple(k for _,(k,b)in f[1][head:-1])),)
                t=tuple(k for _,(k,b)in f[1][head:-1])+(f[1][-1][1][0]+1,)
                yield (Pack(((0,d+1),),t),)
                return
            if m==1:
                t=tuple(k for _,(k,b)in f[1][head:])
                if t and not t[-1]:yield (Pack(((0,d+1),),t),)
                if len(f[-1])>=2:
                    cols=f[-1][:-1]+((1,(f[-1][-1][1][0]+1,())),)
                    try:q=parse_fee(zero(d),letter(cols))
                    except IndexError:q=None
                    if q is not None:yield (q,)
            yield (Pack(((0,0),)),)*m
            data=zero(d)
            out=[]
            for i,c in enumerate(f[2:],1):
                if i==m and out:
                    t=tuple((r,j)for _,r,j in data[1][-1][:-1])
                    yield tuple(out)+(Pack(t),)
                try:z=letter(tuple((r,h)for r,h in c if r==i))
                except IndexError:return
                q=parse_fee(data,z)
                if q is None or data[3] and z>data[3][-1]:return
                data=follow(data,q)
                out.append(q)
            yield tuple(out)
        for parts in candidates():
            if parts in tested:continue
            tested.add(parts)
            try:v=Fan(d,parts)
            except ValueError:continue
            h=v.parts[0].j-int(bool(v.parts[0].tail))
            indices={h,h+1,d+1}
            for r,(k,b)in f[-1]:
                if not r and not b and h<=k<=d:indices.add(k+1)
            for i in indices:
                if i>d+1:continue
                try:q=cls(v,i)
                except ValueError:continue
                if q.form()==f:return q
        return None

    @classmethod
    def read(cls,bt,t):
        try:return cls.read_form(gr.encode(t,check=False)) if bt else cls.read_table(w.encode(t,check=False))
        except (ValueError,IndexError):return None


def convert(bt,t):
    q=Return.read(bt,t)
    if q is None:raise ValueError("不在该端点族")
    return q.at(not bt)


def inputs(d=2,L=2,M=3):
    for v in samples(d,L,M):
        h=v.parts[0].j-int(bool(v.parts[0].tail))
        for i in range(h,v.d+2):
            try:z=Return(v,i)
            except ValueError:continue
            yield z


def run(d=2,L=2,M=3):
    from full.embedding import bt_standard
    from low.native_bt import show_bt
    X={}
    c=Counter()
    for t in inputs(d,L,M):
        y=t.y()
        b=t.bt()
        assert w.standard(y),(y,t)
        assert t==Return.read_table(t.table())==Return.parse(t.label())
        assert Return.read(True,b)==t==Return.read(False,y),(t.label(),Return.read(True,b),show_bt(b))
        if not bt_standard(b):
            if not c['not_standard']:print('nonstd',t.label(),y,show_bt(b),flush=True)
            c['not_standard']+=1
        if t.case in ('copy','rise'):
            for n in range(1,5):
                v,z=t.active(n)
                assert raw.step(t.table(),n)==w.encode(v,check=False),(t,n,v)
                assert bt_standard(z)
                assert gr.decode(gr.step(t.form(),n))<=z<gr.decode(gr.step(t.form(),n+3)),(t,n,v,z)
                c['branches']+=1
        c[t.case]+=1
        assert y not in X
        X[y]=(b,t)
    vals=sorted(X)
    for u,v in zip(vals,vals[1:]):
        b,p=X[u];q,r=X[v]
        if b>=q:
            if c['collision']<4:print('reverse',u,v,p.label(),r.label(),show_bt(b),show_bt(q))
            c['collision']+=1
    return dict(c)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
