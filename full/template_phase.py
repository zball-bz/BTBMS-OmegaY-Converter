"""在活动名价格中同时使用任意次数和闭价的根列，按实际可见寄存列计算增量。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache,total_ordering
from full import weak_y as wy, polynomial_y as poly
from low.native_bt import _copy
if __package__:
    from . import template_replay as rp
else:
    import template_replay as rp
op,sx,ep,zz=rp.op,rp.sx,rp.ep,rp.zz
seq,num,old=rp.seq,rp.num,rp.old
NONE=(0,())


def digit(h):
    return ((),)*h if type(h)is int and h>=0 else h


def cmp(a,b):
    return a[0]-b[0] if a[0]!=b[0] else ep.compare_cnf(a[1],b[1])


@total_ordering
@dataclass(frozen=True)
class Fee:
    values:tuple=()

    def __lt__(self,other):
        if not isinstance(other,Fee):return NotImplemented
        for x,y in zip(self.values,other.values):
            z=cmp(x,y)
            if z:return z<0
        return len(self.values)<len(other.values)

    @property
    def last(self):return self.values[-1] if self.values else NONE

    def prefix(self,i):return Fee(self.values[:i])

    def extend(self,key):return Fee(self.values+(key,))

    def word(self):return ep.Atom((1,self))

    def valid(self,d):
        for r,v in self.values:
            if type(r)is not int or not 0<=r<d or not ep.valid_cnf(v):return False
            if any(t or type(i)is not int or i<0 for t,i in ep.leaves(v)):return False
        return all(cmp(x,y)>=0 for x,y in zip(self.values,self.values[1:]))

    def bt(self):
        if not self.values or self.values[0]==NONE:return (zz.bare(len(self.values)+2),)
        return (zz.column((r,(),op._restore(True,v))for r,v in self.values),)


def high(*pairs):
    return Fee(tuple((n,digit(v))for n,v in pairs)).word()


def bare(n):
    if n<2:raise ValueError("根列至少两裸")
    return high(*([NONE]*(n-2)))


def support(t):
    for b,f in ep.leaves(t):
        if not b:yield f
        else:
            for _,v in f.values:yield from (i for _,i in ep.leaves(v))


def _check(d,t):
    if type(d)is not int or d<1 or not t or not ep.valid_cnf(t):
        raise ValueError("需正档及非空康托尔式")
    for b,k in ep.leaves(t):
        if b==0 and type(k)is int and k>=0:continue
        if b==1 and isinstance(k,Fee)and k.valid(d):continue
        raise ValueError("闭价行不在本域")


def _asprice(es,v):
    def mark(g):
        a,cs,t=zz.peel_all(g)
        if len(a)!=1:raise ValueError("有额外实后体")
        if a[0][0][1]:
            val=[]
            for k,r,V in zz.open_column(a[0]):
                if r:raise ValueError("根列有开价")
                val.append((k,op._old(True,V)))
            f=Fee(tuple(val))
        else:f=bare(len(a[0])).name[1]
        if f.bt()!=a:raise ValueError("未取出根列")
        return op.leading(f,_asprice(cs,t))
    return num(tuple(map(mark,es))+seq(op._old(True,v)))


def G(i,d):return wy.extend((),i,d)
L=G(0,0)


def _save(a,p,y,c):
    value=wy._save(p,c)
    if (all(not h or h[0][2]<=5 for h in c)
        and all(isinstance(b,wy.Profile)for b in p)
        and sum(len(p[i].available)+1 for i,h in enumerate(c)if h)<2400):
        return value,wy._profile(p,c,value)
    return value,poly.Profile(a+(c,),y+(value,))


@lru_cache(maxsize=1024)
def _base(path):
    if not path:
        a=((),(L,),(L,G(1,0)))
        y=(1,2,4)
        p=()
        for c,v in zip(a,y):p+=(wy._profile(p,c,v),)
        return a,p,y,0
    a,p,y,t=_base(path[:-1])
    i=len(y)-1
    d,v=path[-1]
    g=G(i,d)
    c=a[-1]+(g,)
    u,q=_save(a,p,y,c)
    if v:t+=p[-1].mass(G(i,d+1))
    return a+(c,),p+(q,),y+(u,),t


@lru_cache(maxsize=4096)
def _frame(d,path):
    a,p,y,t=_base(path)
    i=len(y)-1
    g=G(i,d)
    x,q=_save(a,p,y,a[-1]+(g,))
    r=q.mass(g)
    return x+t,x+r+t,x+2*r+t


@lru_cache(maxsize=4096)
def _slot(path,d):
    a,p,y,t=_base(path)
    u=y[-1]+t
    z=u+p[-1].mass(G(len(y)-1,d+1))
    return z-1,z,2*z-u-1,2*z-u


@lru_cache(maxsize=4096)
def _gap(path,k,d,terminal=False):
    a,p,y,_=_base(path)
    j=len(y)-1
    if terminal and k==2:return 3,0
    s=k-1
    g=G(s,d)
    c=a[s]+(g,)+((a[s][-1] if terminal else g),)*(j-s)
    if not d:return wy._save(p,c)-y[-1],0
    z,q=_save(a,p,y,c)
    return z-y[-1],q.mass(g)


@lru_cache(maxsize=8192)
def _selector(path,key):
    d,v=key
    if not v:return ()
    _,z,_,b=_slot(path,d)
    ref=op.install(False,1,v)[2:]
    return (z,)+tuple(h+b-14 for h in ref)


@dataclass(frozen=True)
class Event:
    kind:str
    path:tuple
    arg:object=None
    parent:int=-1

    def move(self,k,record,width):
        path=self.path[:k-3]+(record,)+self.path[k-3:]
        arg=self.arg
        if self.kind=='point':
            l,d,p=arg
            arg=(l+int(l>=k),d,p)
        return Event(self.kind,path,arg,self.parent+width if self.parent>=0 else -1)


class History:
    def __init__(self,d,source=None):
        self.d=d
        self.source=source
        self.events=[]
        self.out=[]
        self.at=[]
        self.start=[]
        self.path=()
        self.roots=[None,None,0]
        self.roles=[None,None,Fee()]
        self.parents=[]
        self.emit('root')
        self.emit('head')

    def add(self,e):
        kind,arg,path=e.kind,e.arg,e.path
        if kind=='root':
            a,p,y,t=_base(path)
            w=(y[-1]+t,)
        elif kind=='head':w=_frame(self.d,path)[:2]
        elif kind=='body':w=_frame(self.d,path)[2:]
        elif kind=='selector':w=_selector(path,arg)
        elif kind=='tail':w=op._weak_y(self.at[e.parent],op._restore(False,arg))
        elif kind=='point':
            l,d,pulse=arg
            gap,r=_gap(path,l,d,pulse<0)
            x=self.at[e.parent]+gap
            w=(x,) if pulse<1 else (x,x+r,x+2*r,x+2*r+gap+1)
        else:raise ValueError("无此记录")
        if self.source is not None and self.source[len(self.out):len(self.out)+len(w)]!=w:
            raise ValueError("数字串回放不吻合")
        i=len(self.at)
        self.events.append(e);self.start.append(len(self.out));self.at.append(w[0] if w else None)
        self.out.extend(w)
        return i

    def emit(self,kind,arg=None,parent=-1,path=None):
        return self.add(Event(kind,self.path if path is None else path,arg,parent))

    def register(self,k,f,b):
        s=self.roots[k-1]
        pre=self.path[:k-3]
        d,v=f.last
        self.emit('selector',f.last,path=pre)
        q=(d,bool(v))
        pos=self.emit('root',path=pre+(q,))
        width=pos-s
        for i in range(s+1,b):self.add(self.events[i].move(k,q,width))
        self.roots=self.roots[:k]+[pos]+[v+width for v in self.roots[k:]]
        self.roles.insert(k,f)
        self.path=pre+(q,)+self.path[k-3:]
        self.parents=[i+width for i in self.parents]

    def high(self,f,last):
        k=next((i for i in range(2,len(self.roles))if self.roles[i]>=f),len(self.roles))
        while True:
            i=len(f.values)-1
            while i>0 and f.prefix(i) not in self.roles:i-=1
            left=f.prefix(i+1)
            key=left.last
            if last and left==f and key==NONE:
                self.emit('point',(k,0,-1),self.parents[-1])
                return
            if k<len(self.roles) and f==self.roles[k] and (not last or not key[1]):
                d,v=key
                m=self.emit('point',(k,d,int(bool(d) and not v)),self.parents[-1])
                if not last:self.parents.append(m)
                return
            b=self.emit('point',(k,0,0),self.parents[-1])
            if last and left==f and key[1]:
                self.emit('selector',key,path=self.path[:k-3])
                return
            self.register(k,left,b)
            if f>left:k+=1

    def write(self,t):
        ops=list(rp._ops(t))
        end=max(i for i,(k,_)in enumerate(ops)if k!='pop')
        for i,(kind,f)in enumerate(ops[:end+1]):
            if kind=='pop':self.parents.pop()
            elif kind=='component':self.parents.append(self.emit('body'))
            elif kind=='tail':self.emit('tail',f,self.parents[-1])
            else:self.high(f,i==end)
        return tuple(self.out)


def install(bt,d,t):
    _check(d,t)
    if bt:return (op.dc.HEAD,)+_copy(zz.single(d-1,*rp._forest(t))[1:],0,1)
    if t==bare(2):return rp.ll.unit(d,2)
    if not any(a for a,x in ep.leaves(t)):return op.install(False,d,t)
    return History(d).write(t)


class Reader(History):
    def head(self):return self.source[len(self.out)] if len(self.out)<len(self.source)else None

    def choice(self,k):
        p=self.path[:k-3]
        x=self.head()
        e=x-_slot(p,0)[0]
        if e<0 or e>self.d:raise ValueError("选择数不在早槽范围")
        n=len(self.out)+1
        if e==0 or n<len(self.source) and self.source[n]>_slot(p,e-1)[3]:
            key=(e,());terminal=False
        else:
            _,_,lower,b=_slot(p,e-1)
            z=n
            while z<len(self.source) and self.source[z]>=b:z+=1
            t=(4,9)+tuple(v+14-b for v in self.source[n:z])
            _,val=op.project(False,t)
            if any(a for a,f in ep.leaves(val)):raise ValueError("选位内有开价")
            if z<len(self.source) and self.source[z]!=lower:raise ValueError("未见新位置")
            key=(e-1,val);terminal=z==len(self.source)
        i=k-1
        while i>2 and cmp(self.roles[i].last,key)<0:i-=1
        f=self.roles[i].extend(key)
        if not self.roles[k-1]<f or k<len(self.roles) and (f>self.roles[k]or f==self.roles[k] and not terminal):
            raise ValueError("插入次序不合格")
        return f,terminal

    def child(self):
        while True:
            z=self.head()
            u=self.parents[-1]
            gap=z-self.at[u]
            terminal=len(self.out)+1==len(self.source)
            if terminal:
                k=next((i for i in range(2,len(self.roles)+1)
                        if _gap(self.path,i,0,True)[0]==gap),None)
                if k is None:raise ValueError("没有终末位置")
                self.emit('point',(k,0,-1),u)
                return (Fee() if k==2 else self.roles[k-1].extend(NONE)).word()
            live=False
            for k in range(2,len(self.roles)+1):
                if k<len(self.roles):
                    d,v=self.roles[k].last
                    if gap==_gap(self.path,k,d)[0] and (
                        d or self.source[len(self.out)+1]>=_frame(self.d,self.path)[2]):
                        live=True;break
                if gap==_gap(self.path,k,0)[0]:break
            else:raise ValueError("未见高名")
            if live:
                f=self.roles[k]
                i=self.emit('point',(k,d,int(bool(d)and not v)),u)
                self.parents.append(i)
                r=self.inside()
                self.parents.pop()
                return op.leading(f,r)
            if k<3:raise ValueError("不能早于空下标")
            b=self.emit('point',(k,0,0),u)
            f,finish=self.choice(k)
            if finish:
                self.emit('selector',f.last,path=self.path[:k-3])
                return f.word()
            self.register(k,f,b)

    def inside(self):
        z=[]
        while self.head()is not None:
            parent=self.parents[-1]
            m=self.at[parent]
            if self.head()<=m:break
            if self.head()>m+1:
                z.append(self.child())
                continue
            start=len(self.out);j=start+1
            while j<len(self.source) and self.source[j]>m:j+=1
            a=(1,)+tuple(1+x-m for x in self.source[start:j])
            if not op.gy.thin_standard(a):raise ValueError("普通尾不合格")
            v=op._old(False,op.gy.oy.log_omega(a))
            self.emit('tail',v,parent)
            z.extend(seq(v))
            break
        return num(tuple(z))

    def run(self):
        out=[]
        while self.head() is not None:
            self.parents.append(self.emit('body'))
            out.append(self.inside())
            self.parents.pop()
        return num(tuple(out))


def project(bt,h):
    if bt:
        w=((),)+_copy(h[1:],1,-1)
        if len(w)!=2 or len(w[1])!=1:raise ValueError("不是单价根列")
        k,t,u=zz.split(w)
        d=k+1
        q=_asprice(t,u)
    else:
        if len(h)<2 or h[0]!=4:raise ValueError("实头首位错误")
        d=h[1]-8
        if h==rp.ll.unit(d,2):q=bare(2)
        elif h<rp.ll.unit(d,2):_,q=op.project(False,h)
        else:q=Reader(d,h).run()
    if install(bt,d,q)!=h:raise ValueError("回写不同")
    return d,q


def atom(bt,h):
    try:return install(not bt,*project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):pass
    try:return op.anchor(not bt,op.is_anchor(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def _terms(t,mapping):
    def rename(c):
        side,f=c
        if not side:return c
        return 1,Fee(tuple((mapping[d],v) for d,v in f.values))
    return ep.rename_cnf(t,{s:rename(s)for s in ep.leaves(t)})


def _grade(g,mapping):
    return tuple(tuple((p,(mapping[d],_grade(u,mapping)))for p,(d,u)in c)for c in g)


def compact(d,t):
    """返回真根列的次数表，保留完整开口。不会实际展开 d 个双宿主。"""
    from full import grades
    _check(d,t)
    ds=sorted({0,d-1}|{j for a,f in ep.leaves(t) if a for j,v in f.values})
    ii={r:i for i,r in enumerate(ds)}
    b=((),)+_copy(install(True,ii[d-1]+1,_terms(t,ii))[1:],1,-1)
    return _grade(grades.encode(b,check=False),ds)


def read_compact(g):
    from full import grades,grade_order
    ds=sorted({0}|{i//2 for i in grade_order.marks(g)})
    ii={r:i for i,r in enumerate(ds)}
    if any(type(j)is not int or j<0 for j in ds):raise ValueError("次数不合格")
    b=grades.decode(_grade(g,ii))
    h=(op.dc.HEAD,)+_copy(b[1:],0,1)
    k,v=project(True,h)
    t=_terms(v,ds)
    d=ds[k-1]+1
    if compact(d,t)!=g:raise ValueError("收起后不相等")
    return d,t


def place(d,t,bt):
    h=install(bt,d,t)
    return ((),)+_copy(h[1:],1,-1) if bt else (1,2)+h


def last_fee(t):
    q=op.rightmost(t)
    if not q or not q[0] or not q[1].last[1]:raise ValueError("末价不是非空闭价")
    return q[1]


def branch(d,t,n,*,check=True):
    """返回第 n 支的两端价格、BT 下支数和是否精确。n 从 1 起。"""
    if type(n)is not int or n<1:raise ValueError("须取正的支数")
    f=last_fee(t)
    k,w=f.last
    if seq(w)[-1]:raise ValueError("末笔闭价须为后继")
    v=num(seq(w)[:-1])
    key=(k,v)
    p=f.values[:-1]
    y=place(d,t,False)
    ledger=Reader(d,y[2:])
    ledger.run()
    l=0
    while Fee(p+(key,)*(l+1))in ledger.roles:l+=1
    j=l+n+int(not k or bool(v))
    q=j+int(not p and key==NONE)
    lo=rp.replace(t,Fee(p+(key,)*j))
    hi=rp.replace(t,Fee(p+(key,)*(j+1)))
    exact=bool(v) or not k and t==f.word()
    if check:
        from low.native_bt import bt_step
        b=place(d,t,True)
        if bt_step(b,q)!=place(d,lo,True) or bt_step(b,q+1)!=place(d,hi,True):
            raise ArithmeticError("BT 真支没有还原")
        u=wy.step(y,n,check=False)
        a=place(d,lo,False)
        if exact and u!=a or not exact and not a<u<place(d,hi,False):
            raise ArithmeticError("Y 真支没有被夹住")
    return lo,hi,q,exact
