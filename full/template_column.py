"""完整根列版本，前几枚直接闭段可以有不同高度。"""
from __future__ import annotations
from low.native_bt import _copy
if __package__:
    from . import template_slots as sl
else:
    import template_slots as sl
op,sx,ep,wy,zz=sl.op,sl.sx,sl.ep,sl.wy,sl.zz
ph,tr=sl.ph,sl.tr
Name,high,bare,old,A,NONE=sl.Name,sl.high,sl.bare,sl.old,sl.A,sl.NONE


def _check(f):
    if not isinstance(f,Name):raise ValueError("需要整列的下标")
    d=f.values[0][0]+1 if f.values else 1
    sl._check(d,f.word())


class Root(sl.History):
    def __init__(self,source=None):
        self.d=1
        self.source=source
        self.events=[]
        self.out=[]
        self.at=[]
        self.start=[]
        self.path=()
        self.roots=[None,None,0]
        self.roles=[None,None,ph.Fee()]
        self.parents=[]
        self.boundary=None
        self.emit('root')

    def highest(self):return self.boundary

    def degree_bound(self,k):
        if k==len(self.roles):return self.d
        d,v=self.roles[k].last
        return d+int(bool(v))

    def payment_end(self):return ph._frame(self.d,self.path)[0]+1

    def choice(self,k):
        prior=self.d
        try:
            self.d=self.degree_bound(k)
            return super().choice(k)
        finally:self.d=prior

    def push(self,d,v):
        self.path+=((d,bool(v)),)
        self.roots.append(self.emit('root'))
        self.roles.append(self.roles[-1].extend((d,v)))

    def single(self,d,extra):
        _,x,_,b=ph._slot(self.path,d-1)
        t=ph._gap(self.path,2,0)[0] if extra else 3
        self.out.extend((x,b,b+t))
        if extra:self.out.append(b)

    def put(self,f):
        i=sl._first(f)
        for j,(d,v) in enumerate(f.values):
            if i==j:
                self.boundary=sl.reserve(f)
                self.d=d+1
                self.parents=[self.roots[-1]]
                tail=f.values[i+1:]
                if v==A and tail in [(),(NONE,)]:
                    self.single(d+1,bool(tail))
                else:self.high(f,True)
                break
            if v:
                self.emit('selector',(d,v))
                if j==len(f.values)-1:break
            elif j==len(f.values)-1 and d:
                self.emit('point',(len(self.roles),d,1),self.roots[-1])
                break
            self.push(d,v)
        return tuple(self.out)


def install(bt,f):
    _check(f)
    if bt:return (op.dc.HEAD,)+(_copy(f.bt(),0,1) if f.values else ())
    return Root().put(f)


class Reader(Root,sl.Reader):
    def run(self):
        while self.head()is not None:
            p=self.roles[-1]
            e=self.head()-ph._slot(self.path,0)[0]
            if e<0:raise ValueError("下一直接要求太小")
            if not e:
                self.push(0,())
                continue
            pos=len(self.out)
            x=self.head()
            _,_,N,b=ph._slot(self.path,e-1)
            r=self.source[pos:]
            if r==(x,b,b+3):return Name(p.values+((e-1,A),))
            if r==(x,b,b+ph._gap(self.path,2,0)[0],b):
                return Name(p.values+((e-1,A),NONE))
            if len(r)==1 or r[1]<=b:
                j=1
                while j<len(r) and r[j]>=b:j+=1
                _,v=op.project(False,(4,9)+tuple(q+14-b for q in r[1:j]))
                if sl.opened(v):raise ValueError("直接闭价用了开口")
                self.emit('selector',(e-1,v))
                if j==len(r):return Name(p.values+((e-1,v),))
                if r[j]!=N:raise ValueError("直接闭价缺少收尾")
                self.push(e-1,v)
                continue
            self.d=e
            self.boundary=p.extend((e,()))
            _,F,M=ph._frame(e,self.path)
            if r[1]>F:
                self.push(e,())
                continue
            H=ph._gap(self.path,len(self.roles),e)[0]
            if r==(x,F,M,M+H+1):
                return Name(self.boundary.values)
            i=self.emit('point',(len(self.roles),e,0),self.roots[-1])
            self.parents.append(i)
            f=self.extra(self.boundary)
            if self.head()is not None:raise ValueError("含另一枚外层根列")
            return f
        return Name(self.roles[-1].values)


def project(bt,h):
    if bt:
        if not h or h[0]!=op.dc.HEAD:raise ValueError("不是双裸实头")
        if len(h)==1:return Name()
        g=_copy(h[1:],1,-1)
        if len(g)!=1 or not g[0]:raise ValueError("需要单列")
        v=tr._asprice((g,),())
        if not isinstance(v,ep.Atom):raise ValueError("不是原子下标")
        f=v.name[1]
    else:
        if not h or h[0]!=4:raise ValueError("不是 Y 实头")
        if len(h)==1:return Name()
        f=Reader(h).run()
    if install(bt,f)!=h:raise ValueError("回读不同")
    return f


def atom(bt,h):
    try:return install(not bt,project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def preimage(h,*,check=True):
    """把 4 块对 q=1 的直接投影截到第一枚 4 以前。"""
    st=op.py.st
    if not h or h[0]!=4 or any(k<=4 for k in h[1:]):
        raise ValueError("需要一枚 4 块")
    L,B=wy.extend((),0,0),wy.extend((),1,0)
    a,_=wy.packed(st.BASE+h,False)
    z=[(),(L,)]
    for c in a[3:]:
        r=max((j for j in range(2,len(c))if c[j]==B),default=-1)
        if c[2]==L and c[1]==B:r=max(r,2)
        if r<0:
            u=c[:1]+tuple(wy.moved(g,2,-1)for g in c[2:])
        else:
            u=tuple(min(B,g)for g in z[r-1])+(B,)+tuple(wy.moved(g,2,-1)for g in c[r+1:])
        if not any(u[2:]) and u[1]<=B:break
        z.append(u)
        if r>=0:break
    return wy.decode(tuple(z),check=check)


def single_code(h,*,check=True):
    """已知单字母满足双裸码准入条件。不逐个计算其他返回。"""
    u=preimage(h,check=check)
    v=u if len(u)>2 and op.dc.lift(False,u)==h else u+h
    if check and (not op.py.st.standard(v) or op.dc.encode(False,v,check=False)!=(h,)):
        raise ValueError("不是许可的单字母码")
    return v


def true_word(bt,f,*,check=True):
    _check(f)
    if bt:return ((),)+f.bt()
    h=install(False,f)
    if sx.last_bare(False,h):h=h[:-1]+(h[-1]-1,)
    return sx.crown(single_code(h,check=check),check=False)


def from_true(bt,y,*,check=True):
    """读回普通标准项中的整列参数。BT 的许可证由重装后的结构归纳保证。"""
    if bt:
        if not y or y[0] or len(y)!=2:raise ValueError("只接受单根及一个孩子")
        h=(op.dc.HEAD,)+(_copy(y[1:],0,1) if y[1]!=op.dc.HEAD else ())
    else:
        t=sx.open_crown(y,check=check)
        w=op.dc.encode(False,t,check=False)
        if len(w)!=1:raise ValueError("需要一枚双裸字母")
        h=w[0]
        if len(h)>1 and list(op.py._events(op.py.st.BASE+h,3))[-1][-1]==2:
            h=h[:-1]+(h[-1]+1,)
    f=project(bt,h)
    if true_word(bt,f,check=False)!=y:raise ValueError("原项回读不同")
    return f


def compact(f):
    from full import grades
    _check(f)
    ds=sorted({0,*tr._degrees(f.word())})
    positions={r:i for i,r in enumerate(ds)}
    lo=tr._terms(f.word(),positions).name[1]
    return ph._grade(grades.encode(((),)+lo.bt(),check=False),ds)


def read_compact(g):
    from full import grades,grade_order
    ds=sorted({0}|{x//2 for x in grade_order.marks(g)})
    positions={r:i for i,r in enumerate(ds)}
    w=grades.decode(ph._grade(g,positions))
    h=(op.dc.HEAD,)+(_copy(w[1:],0,1) if w!=((),op.dc.HEAD) else ())
    f=tr._terms(project(True,h).word(),ds).name[1]
    if compact(f)!=g:raise ValueError("整列压缩表回读错误")
    return f
