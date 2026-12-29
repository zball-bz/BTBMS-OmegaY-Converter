"""根列末价可以重新开放，准许同档任意有限次嵌套。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache, total_ordering
from low.native_bt import _copy
if __package__:
    from . import template_phase as ph
else:
    import template_phase as ph

op,sx,rp,ep,zz=ph.op,ph.sx,ph.rp,ph.ep,ph.zz
wy=ph.wy
old=op.old
seq,num=op.seq,op.num
NONE=ph.NONE


def opened(v):
    return any(a for a,k in ep.leaves(v))


@total_ordering
@dataclass(frozen=True)
class Name:
    values:tuple=()

    @property
    def last(self):return self.values[-1] if self.values else NONE

    def word(self):return ep.Atom((1,self))

    def __lt__(self,other):
        if not isinstance(other,Name):return NotImplemented
        for a,b in zip(self.values,other.values):
            c=ph.cmp(a,b)
            if c:return c<0
        return len(self.values)<len(other.values)

    def round(self):
        d,v=self.last
        return ph.Fee(self.values[:-1]+((d+1,()),) if opened(v) else self.values)

    def bt(self):
        if not self.values or self.values[0]==NONE:return (zz.bare(len(self.values)+2),)
        return (zz.column((k,*rp._forest(t)) for k,t in self.values),)


def high(*pairs):return Name(tuple((d,ph.digit(u)) for d,u in pairs)).word()


def bare(n):
    if type(n)is not int or n<2:raise ValueError("至少两裸")
    return Name((NONE,)*(n-2)).word()


A=bare(2)


def _open(f,v):
    if not f.values or not f.last[0] or f.last[1]:raise ValueError("没有预留的正纯次")
    return Name(f.values[:-1]+((f.last[0]-1,v),))


def _check(d,t):
    if type(d)is not int or d<1 or not t:raise ValueError("档次和价格应为正数")
    done=set()
    def check(v,top):
        if not ep.valid_cnf(v):raise ValueError("需要正规式")
        for a,f in ep.leaves(v):
            if not a:
                if type(f)is not int or f<0:raise ValueError("低名错误")
                continue
            if not isinstance(f,Name) or a!=1:raise ValueError("高名错误")
            if top and not f<top:raise ValueError("末价内的高名必须早于所在的整列")
            if f in done:continue
            for i,(k,x) in enumerate(f.values):
                if type(k)is not int or not 0<=k<d:raise ValueError("过高次数")
                if i and ph.cmp(f.values[i-1],(k,x))<0:raise ValueError("同列价格上升")
                if i+1<len(f.values) and opened(x):raise ValueError("只可在末槽开放")
                check(x,f)
            done.add(f)
    check(t,None)


def support(t):
    for a,f in ep.leaves(t):
        if not a:yield f
        else:
            for _,w in f.values:yield from support(w)


def _asprice(es,v):
    def one(e):
        x,children,u=zz.peel_all(e)
        if len(x)!=1:raise ValueError("高名含独立实后体")
        if x[0][0][1]:
            f=Name(tuple((k,_asprice(r,z))for k,r,z in zz.open_column(x[0])))
        else:f=bare(len(x[0])).name[1]
        if f.bt()!=x:raise ValueError("根列没有按整价分解")
        return op.leading(f,_asprice(children,u))
    return num(tuple(map(one,es))+seq(op._old(True,v)))


@lru_cache(maxsize=4096)
def _first(path,k,d):
    a,p,y,_=ph._base(path)
    j=len(y)-1
    if k>j:return ph._gap(path,k,d-1)[0]
    h=wy.extend(ph.G(k-1,d),j,0)
    c=a[k-1]+tuple(p[i].floor(h) for i in range(k-1,j+1))
    return wy._save(p,c)-y[-1]


class History(ph.History):
    def add(self,e):
        if e.kind=='point' and e.arg[2] in [2,3]:
            k,d,pulse=e.arg
            m=self.at[e.parent]
            if pulse==2:
                g,r=ph._gap(e.path,k,d)
                v=(m+g,m+g+r)
            else:v=(m+_first(e.path,k,d),)
        elif e.kind=='body' and e.parent>=0:
            owner=self.events[e.parent]
            k,d,_=owner.arg
            _,r=ph._gap(e.path,k,d)
            v=(self.at[e.parent]+2*r,)
        elif e.kind=='last':
            k,d=e.arg
            _,z,_,b=ph._slot(e.path[:k-3],d-1)
            v=(z,b,b+3)
        else:return super().add(e)
        if self.source is not None and self.source[len(self.out):len(self.out)+len(v)]!=v:
            raise ValueError("升层后未保持前缀")
        self.start.append(len(self.out))
        self.out.extend(v)
        self.events.append(e)
        self.at.append(v[0])
        return len(self.events)-1

    def high(self,f,last):
        d,v=f.last
        h=f.round()
        if not opened(v):return super().high(h,last)
        k=next((i for i in range(2,len(self.roles))if self.roles[i]>=h),len(self.roles))
        while True:
            q=len(h.values)-1
            while q and h.prefix(q)not in self.roles:q-=1
            if q+1==len(h.values):
                if last and v==A:
                    self.emit('point',(k,0,0),self.parents[-1])
                    self.emit('last',(k,d+1))
                    return
                if h==ph.Fee(((self.d,()),)) or k<len(self.roles)and self.roles[k]==h:break
            b=self.emit('point',(k,0,0),self.parents[-1])
            self.register(k,h.prefix(q+1),b)
            if q+1<len(h.values):k+=1
        short=v==A
        i=self.emit('point',(k,d+1,3 if short else 2),self.parents[-1])
        self.parents.append(i)
        if not short:self.write_body(v,True,last)

    def write_body(self,t,nested,last):
        ops=list(rp._ops(t))
        end=max(i for i,(k,f)in enumerate(ops)if k!='pop')
        for i,(kind,z)in enumerate(ops):
            if last and i>end:break
            if kind=='pop':self.parents.pop()
            elif kind=='component':
                self.parents.append(self.emit('body',parent=self.parents[-1] if nested else -1))
            elif kind=='tail':self.emit('tail',z,self.parents[-1])
            else:self.high(z,last and i==end)

    def write(self,t):
        self.write_body(t,False,True)
        return tuple(self.out)


def install(bt,d,t):
    _check(d,t)
    if bt:return (op.dc.HEAD,)+_copy(zz.single(d-1,*rp._forest(t))[1:],0,1)
    if t==A:return rp.ll.unit(d,2)
    if not opened(t):return op.install(False,d,t)
    return History(d).write(t)


class Reader(History,ph.Reader):
    def _end(self,k,d):
        key=(d,())
        j=k-1
        while j>2 and ph.cmp(self.roles[j].last,key)<0:j-=1
        return _open(self.roles[j].extend(key),A)

    def _pulse(self,k,d,virtual):
        gap,r=ph._gap(self.path,k,d)
        x=self.head()
        pos=len(self.out)
        if self.source[pos+1:pos+2]!=(x+r,):
            raise ValueError("缺少第一副列")
        if self.source[pos+2:pos+3]!=(x+2*r,):raise ValueError("缺少第二副列")
        if self.source[pos+3:pos+4]==(x+2*r+gap+1,):
            if virtual:raise ValueError("虚拟上界不能作真名")
            return 1
        return 2

    def child(self):
        while True:
            x=self.head()
            u=self.parents[-1]
            gap=x-self.at[u]
            last=len(self.out)+1==len(self.source)
            if last:
                k=next((i for i in range(2,len(self.roles)+1)
                        if ph._gap(self.path,i,0,True)[0]==gap),None)
                if k is None:raise ValueError("没有末标")
                self.emit('point',(k,0,-1),u)
                return (Name(self.roles[k-1].values+(NONE,)) if k>2 else Name()).word()
            future=self.source[len(self.out)+1]
            pulse=None
            for k in range(2,len(self.roles)+1):
                virtual=k==len(self.roles)
                role=ph.Fee(((self.d,()),)) if virtual else self.roles[k]
                d,v=role.last
                if d and not v and _first(self.path,k,d)==gap and (
                        not virtual or d>1 or future>=ph._frame(self.d,self.path)[2]):
                    pulse=3;break
                if gap==ph._gap(self.path,k,d)[0] and (
                        d or future>=ph._frame(self.d,self.path)[2]):
                    pulse=self._pulse(k,d,virtual) if d and not v else 0
                    break
                if gap==ph._gap(self.path,k,0)[0]:break
            else:raise ValueError("未识别高孩子")
            if pulse is not None:
                i=self.emit('point',(k,d,pulse),u)
                self.parents.append(i)
                if pulse==2:f=_open(role,self.body(True))
                elif pulse==3:f=_open(role,A)
                else:f=Name(role.values)
                t=self.inside()
                self.parents.pop()
                return op.leading(f,t)
            if k<3:raise ValueError("空名以下没有余地")
            b=self.emit('point',(k,0,0),u)
            if len(self.source)==len(self.out)+3:
                z,y,t=self.source[-3:]
                p=self.path[:k-3]
                degree=z-ph._slot(p,0)[0]
                if 0<degree<=self.d and y==ph._slot(p,degree-1)[3] and t==y+3:
                    self.emit('last',(k,degree))
                    return self._end(k,degree).word()
            f,stop=self.choice(k)
            if stop:
                self.emit('selector',f.last,path=self.path[:k-3])
                return Name(f.values).word()
            self.register(k,f,b)

    def body(self,nested):
        out=[]
        while self.head()is not None:
            p=self.parents[-1] if nested else -1
            if nested:
                u=self.events[p]
                k,d,_=u.arg
                _,r=ph._gap(u.path,k,d)
                if self.head()!=self.at[p]+2*r:break
            self.parents.append(self.emit('body',parent=p))
            out.append(self.inside())
            self.parents.pop()
        if not out:raise ValueError("价格正文为空")
        return num(tuple(out))


def project(bt,h):
    if bt:
        x=((),)+_copy(h[1:],1,-1)
        if len(x)!=2 or len(x[1])!=1:raise ValueError("非单根单价")
        k,es,v=zz.split(x)
        d,t=k+1,_asprice(es,v)
    else:
        if len(h)<2 or h[0]!=4:raise ValueError("实头起点不合格")
        d=h[1]-8
        if h==rp.ll.unit(d,2):t=A
        elif h<rp.ll.unit(d,2):_,t=op.project(False,h)
        else:t=Reader(d,h).body(False)
    if install(bt,d,t)!=h:raise ValueError("回写不相同")
    return d,t


def atom(bt,h):
    try:return install(not bt,*project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):pass
    try:return op.anchor(not bt,op.is_anchor(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def _terms(t,table):
    def rename(z):
        a,f=z
        if not a:return z
        return 1,Name(tuple((table[d],_terms(v,table)) for d,v in f.values))
    return ep.rename_cnf(t,{z:rename(z) for z in ep.leaves(t)})


def _degrees(t):
    for a,f in ep.leaves(t):
        if a:
            for d,v in f.values:
                yield d
                yield from _degrees(v)


def place(d,t,bt):
    h=install(bt,d,t)
    return ((),)+_copy(h[1:],1,-1) if bt else (1,2)+h


def compact(d,t):
    from full import grades
    _check(d,t)
    ds=sorted({0,d-1,*_degrees(t)})
    positions={r:i for i,r in enumerate(ds)}
    return ph._grade(grades.encode(place(positions[d-1]+1,_terms(t,positions),True),check=False),ds)


def read_compact(g):
    from full import grades,grade_order
    ds=sorted({0}|{x//2 for x in grade_order.marks(g)})
    positions={r:i for i,r in enumerate(ds)}
    w=grades.decode(ph._grade(g,positions))
    h=(op.dc.HEAD,)+_copy(w[1:],0,1)
    k,v=project(True,h)
    d,t=ds[k-1]+1,_terms(v,ds)
    if compact(d,t)!=g:raise ValueError("不是合格的压缩表")
    return d,t


def terminal(t):
    steps=[]
    while True:
        f=ph.last_fee(t)
        steps.append((t,f))
        t=f.last[1]
        if t==A:raise ValueError("末路停在第一枚高名")
        if not opened(t):return steps


def change(steps,target):
    u=target
    for t,f in reversed(steps):
        u=rp.replace(t,Name(f.values[:-1]+((f.last[0],u),)))
    return u


def branch(d,t,n,*,check=True):
    """末路穿过任意多个开价层，直到一枚带后继普通段的槽。"""
    if type(n)is not int or n<1:raise ValueError("须取正的支数")
    steps=terminal(t)
    z,f=steps[-1]
    k,w=f.last
    if seq(w)[-1]:raise ValueError("末段须为后继")
    v=num(seq(w)[:-1])
    p=f.values[:-1]
    key=(k,v)
    y=place(d,t,False)
    ledger=Reader(d,y[2:])
    ledger.body(False)
    l=0
    while ph.Fee(p+(key,)*(l+1))in ledger.roles:l+=1
    a=l+n+int(not k or bool(v))
    q=a+int(not p and key==NONE)
    def lower(i):
        g=rp.replace(z,Name(p+(key,)*i))
        return change(steps[:-1],g)
    lo,hi=lower(a),lower(a+1)
    exact=bool(v) or not k and ph.Fee(f.values)>ledger.roles[-1]
    if check:
        from low.native_bt import bt_step
        b=place(d,t,True)
        if bt_step(b,q)!=place(d,lo,True) or bt_step(b,q+1)!=place(d,hi,True):
            raise ArithmeticError("BT 支未精确还原")
        u=wy.step(y,n,check=False)
        y0=place(d,lo,False)
        y1=place(d,hi,False)
        if exact and y0!=u or not exact and not y0<u<y1:
            raise ArithmeticError(("Y 未落在正确的分支",y0,u,y1,t))
    return lo,hi,q,exact
