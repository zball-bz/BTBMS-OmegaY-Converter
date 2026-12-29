"""有序插入多组强根列。普通叶及闭段参数都用有限下标。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache, total_ordering
from low.native_bt import _copy
from full import template_omega as zz, template_y_weak_epsilon as ep, graft_y as gy
if __package__:
    from . import template_active_limit as ll
else:
    import template_active_limit as ll

op,sx=ll.op,ll.sx
old=op.old
seq,num=op.seq,op.num


@total_ordering
@dataclass(frozen=True)
class Fee:
    """非增的闭价数列。全零串表示在双裸以上再写相应数量的裸槽。"""
    values:tuple=()

    def __lt__(self,other):
        if not isinstance(other,Fee):return NotImplemented
        for a,b in zip(self.values,other.values):
            c=ep.compare_cnf(a,b)
            if c:return c<0
        return len(self.values)<len(other.values)

    def word(self):return ep.Atom((1,self))

    @property
    def last(self):return self.values[-1] if self.values else ()

    @property
    def n(self):
        return 2+len(self.values) if not self.values or not self.values[0] else 0

    def extend(self,v):return Fee(self.values+(v,))

    def check(self):
        for v in self.values:
            if not ep.valid_cnf(v) or any(t or type(i)is not int or i<0 for t,i in ep.leaves(v)):
                return False
        return all(ep.compare_cnf(v,w)>=0 for v,w in zip(self.values,self.values[1:]))

    def bt(self):
        if self.n:return (zz.bare(self.n),)
        return (zz.column((0,(),op._restore(True,v)) for v in self.values),)


def bare(n):
    if type(n)is not int or n<2:raise ValueError("裸列至少两笔")
    return Fee(((),)*(n-2)).word()


def closed(*values):
    def tag(v):
        if type(v)is not int:return v
        if v<0:raise ValueError("闭价不能为负")
        return ((),)*v
    return Fee(tuple(map(tag,values))).word()


def support(t):
    for a,k in ep.leaves(t):
        if not a:yield k
        else:
            for v in k.values:yield from (i for _,i in ep.leaves(v))


def _check(d,t):
    if type(d)is not int or d<1 or not t or not ep.valid_cnf(t):
        raise ValueError("需正档及非空正规价格")
    for a,k in ep.leaves(t):
        if a==0 and type(k)is int and k>=0:continue
        if a==1 and isinstance(k,Fee) and k.check():continue
        raise ValueError("不在本价格表中")


def _small(t):
    return ep.rename_cnf(t,{z:(1,ll.Key(0,z[1].n)) if z[0] else z for z in ep.leaves(t)})


def _big(t):
    return ep.rename_cnf(t,{z:bare(z[1].index).name if z[0] else z for z in ep.leaves(t)})


def _parts(t):
    u=seq(t)
    children=[]
    j=0
    while j<len(u):
        k=max(ep.leaves(u[j]),default=(0,0))
        if not k[0]:break
        w=seq(u[j])
        if w[0]==ep.Atom(k):w=w[1:]
        children.append((k[1],num(w)))
        j+=1
    return tuple(children),num(u[j:])


def _forest(t):
    cs,v=_parts(t)
    return tuple(zz.join_all(k.bt(),*_forest(a)) for k,a in cs),op._restore(True,v)


def _asprice(es,v):
    def mark(g):
        a,cs,t=zz.peel_all(g)
        if len(a)!=1:raise ValueError("含额外的实后体")
        if a[0][0][1]:
            v=[]
            for k,r,V in zz.open_column(a[0]):
                if k or r:raise ValueError("非闭价")
                v.append(op._old(True,V))
            f=Fee(tuple(v))
        else:f=bare(len(a[0])).name[1]
        if f.bt()!=a:raise ValueError("未取出整个根列")
        return op.leading(f,_asprice(cs,t))
    return num(tuple(map(mark,es))+seq(op._old(True,v)))


def _ops(gamma):
    def inside(t):
        es,v=_parts(t)
        for k,q in es:
            yield "high",k
            yield from inside(q)
            yield "pop",None
        if v:yield "tail",v
    for u in seq(gamma):
        yield "component",None
        yield from inside(u)
        yield "pop",None


@lru_cache(maxsize=16384)
def _height(path):
    """path 按低端到高端。True 为一次闭价插入。"""
    j=len(path)+2
    u=1<<j
    extra=sum((1<<(k+2))+1 for k,closed in enumerate(path) if closed)
    return j,u,extra


@lru_cache(maxsize=32768)
def _values(d,path):
    j,u,t=_height(path)
    x,f,_=ll._head(d)
    x+=(u<<1)-8
    f+=((u<<2)-16)+(j-2)*d
    return u+t,x+t,f+t,2*f-x+t,2*f-x+t+u


def _numbers(path):
    _,u,t=_height(path)
    return t+2*u,t+2*u+1,t+3*u+1,t+3*u+2


@lru_cache(maxsize=32768)
def _label(f):
    if not f.last:return ()
    return op.install(False,1,f.last)[2:]


def _prefix(path,f):
    if not f.last:return ()
    _,z,_,v=_numbers(path)
    return (z,)+tuple(q+v-14 for q in _label(f))


def _tagpath(path,k,positive):
    return path[:k-3]+(positive,)+path[k-3:]


@dataclass(frozen=True)
class _Event:
    kind:str
    path:tuple
    arg:object=None
    parent:int=-1

    def up(self,k,positive,width):
        arg=self.arg
        if self.kind=="mark" and arg>=k:arg+=1
        return _Event(self.kind,_tagpath(self.path,k,positive),arg,
                      self.parent+width if self.parent>=0 else -1)


class _History:
    """双向共用的历史。存事件编号和相对名字，不构造可能很宽的地址表。"""
    def __init__(self,d,source=None):
        self.d=d
        self.source=source
        self.events=[]
        self.values=[]
        self.out=[]
        self.parents=[]
        self.roles=[None,None,Fee()]
        self.roots=[None,None,0]
        self.path=()
        self.append("root")
        self.append("cap")

    def add(self,event):
        k=event.kind
        path=event.path
        a=event.arg
        if k=='start':v=_values(self.d,path)[:3]
        elif k=='root':v=_values(self.d,path)[:1]
        elif k=='cap':v=_values(self.d,path)[1:]
        elif k=='prefix':v=_prefix(path,a)
        elif k=='component':v=_values(self.d,path)[3:4]
        elif k=='mark' or k=='terminal':
            base=self.values[event.parent]
            v=(base+ll.gap(len(path)+2,a,k=='terminal'),)
        elif k=='tail':
            base=self.values[event.parent]
            v=op._weak_y(base,op._restore(False,a))
        else:raise RuntimeError("事件错误")
        if self.source is not None and self.source[len(self.out):len(self.out)+len(v)]!=v:
            raise ValueError("回放和实际数字不符")
        i=len(self.events)
        self.out.extend(v);self.events.append(event)
        self.values.append(v[-1] if v else None)
        return i

    def append(self,kind,arg=None,path=None,parent=-1):
        return self.add(_Event(kind,self.path if path is None else path,arg,parent))

    def open(self,fee,whole):
        self.path+=(bool(fee.last),)
        self.roots.append(self.append('root' if whole else 'start'))
        if whole:self.append('cap')
        self.roles.append(fee)

    def start(self,fee,final):
        for i in range(1,len(fee.values)+1):
            f=Fee(fee.values[:i])
            self.append('prefix',f)
            if f==fee and final:return
            self.open(f,f!=fee)

    def grow(self,k,fee,mark):
        """在 k−1 和 k 之间加新名。第 k 格现存的名末价必须是正的。"""
        if not 3<=k<len(self.roles) or not self.roles[k-1]<fee<self.roles[k]:
            raise ValueError("高名未夹在相邻两处之间")
        parent=self.roots[k-1]
        p=self.path[:k-3]
        self.append('prefix',fee,p)
        positive=bool(fee.last)
        new=self.append('root',path=p+(positive,))
        width=new-parent
        for i in range(parent+1,mark):
            self.add(self.events[i].up(k,positive,width))
        self.path=_tagpath(self.path,k,positive)
        self.roots=self.roots[:k]+[new]+[i+width for i in self.roots[k:]]
        self.roles.insert(k,fee)
        self.parents=[i+width for i in self.parents]

    def high(self,fee,last):
        k=next(j for j in range(2,len(self.roles)) if fee<=self.roles[j])
        while True:
            i=len(fee.values)-1
            while i>0 and Fee(fee.values[:i]) not in self.roles:i-=1
            first=Fee(fee.values[:i+1])
            if last and first==fee and not fee.last:
                self.append('terminal',k,parent=self.parents[-1])
                return
            mark=self.append('mark',k,parent=self.parents[-1])
            if self.roles[k]==fee and not last:
                self.parents.append(mark)
                return
            if last and first==fee:
                self.append('prefix',fee,self.path[:k-3])
                return
            self.grow(k,first,mark)
            if fee>first:k+=1


def _write(d,t):
    fees=[f for a,f in ep.leaves(t)if a]
    if not fees or max(fees).n:return ll.install(False,d,_small(t))
    top=max(fees)
    h=_History(d)
    h.start(top,t==top.word())
    if t!=top.word():
        ops=list(_ops(t))
        end=max(i for i,(k,f)in enumerate(ops)if k!='pop')
        for i,(kind,arg) in enumerate(ops[:end+1]):
            if kind=='pop':h.parents.pop()
            elif kind=='component':h.parents.append(h.append('component'))
            elif kind=='tail':h.append('tail',arg,parent=h.parents[-1])
            else:h.high(arg,i==end)
    return tuple(h.out)


def install(bt,d,t):
    _check(d,t)
    if bt:
        z=zz.single(d-1,*_forest(t))
        return (op.dc.HEAD,)+_copy(z[1:],0,1)
    return _write(d,t)


class _Reader(_History):
    def head(self):
        return self.source[len(self.out)] if len(self.out)<len(self.source) else None

    def fee(self,k,top=False):
        p=self.path[:k-3]
        a,z,r,v=_numbers(p)
        if self.head()==a:return self.roles[k-1].extend(()),False
        if self.head()!=z:raise ValueError("缺少正价选择点")
        q=len(self.out)+1
        n=q
        while n<len(self.source) and self.source[n]>=v:n+=1
        t=(4,9)+tuple(u-v+14 for u in self.source[q:n])
        _,arg=op.project(False,t)
        if any(k for k,_ in ep.leaves(arg)):raise ValueError("选择点含高名")
        if n<len(self.source) and self.source[n]!=r:raise ValueError("没有结账点")
        j=k-1
        if not top:
            while j>2 and ep.compare_cnf(self.roles[j].last,arg)<0:j-=1
        return self.roles[j].extend(arg),n==len(self.source)

    def child(self):
        while True:
            m=self.values[self.parents[-1]]
            j=len(self.path)+2
            z=self.head()
            if z is None:raise ValueError("子树意外结束")
            last=len(self.out)+1==len(self.source)
            k=next((p for p in range(2,j+1)if ll.gap(j,p,last)==z-m),None)
            if k is None:raise ValueError("未识别的活动标号")
            if last:
                self.append('terminal',k,parent=self.parents[-1])
                return (self.roles[k-1].extend(()) if k>2 else Fee()).word()
            mark=self.append('mark',k,parent=self.parents[-1])
            if self.head()>=_values(self.d,self.path)[3]:
                f=self.roles[k]
                self.parents.append(mark)
                t=self.inside()
                self.parents.pop()
                return op.leading(f,t)
            if k<3 or not self.roles[k].last:raise ValueError("裸列以前不再增设名字")
            f,end=self.fee(k)
            if end:
                if not self.roles[k-1]<f<=self.roles[k]:raise ValueError("终末名位置错误")
                self.append('prefix',f,self.path[:k-3])
                return f.word()
            self.grow(k,f,mark)

    def inside(self):
        out=[]
        while self.head() is not None:
            m=self.values[self.parents[-1]]
            z=self.head()
            if z<=m:break
            if z>m+1:
                out.append(self.child())
                continue
            i=len(self.out)
            n=i+1
            while n<len(self.source) and self.source[n]>m:n+=1
            r=(1,)+tuple(v+1-m for v in self.source[i:n])
            if not gy.thin_standard(r):raise ValueError("弱尾不是薄词")
            v=op._old(False,gy.oy.log_omega(r))
            self.append('tail',v,parent=self.parents[-1])
            out.extend(seq(v))
            break
        return num(tuple(out))

    def run(self):
        while True:
            if self.head() is None:return self.roles[-1].extend(()).word()
            top,end=self.fee(len(self.roles),top=True)
            self.append('prefix',top)
            if end:return top.word()
            frame=_values(self.d,self.path+(bool(top.last),))
            i=len(self.out)
            whole=self.source[i:i+len(frame)]==frame
            self.open(top,whole)
            if not whole:break
        out=[]
        while self.head() is not None:
            self.parents.append(self.append('component'))
            out.append(self.inside())
            self.parents.pop()
        return num(tuple(out))


def project(bt,h):
    if bt:
        f=((),)+_copy(h[1:],1,-1)
        if len(f)!=2 or len(f[1])!=1:raise ValueError("非单价根")
        k,es,v=zz.split(f)
        d=k+1
        t=_asprice(es,v)
    else:
        if len(h)<2 or h[0]!=4:raise ValueError("需给出实头")
        d=h[1]-8
        if h<ll.limit(d):
            _,t=ll.project(False,h)
            t=_big(t)
        else:t=_Reader(d,h).run()
    if install(bt,d,t)!=h:raise ValueError("重写未能还原输入")
    return d,t


def atom(bt,h):
    try:return install(not bt,*project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        pass
    try:
        return op.anchor(not bt,op.is_anchor(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def place(d,t,bt):
    """一侧的原始相对强词，或 BT 去掉外双裸还原后的真标准项。"""
    h=install(bt,d,t)
    return ((),)+_copy(h[1:],1,-1) if bt else (1,2)+h


def last_fee(t):
    k=op.rightmost(t)
    if not k or not k[0] or not k[1].last:raise ValueError("末路没有闭价")
    return k[1]


def replace(t,new):
    """更换末叶，保留途中被普通加法吸收掉的各个首名。"""
    cs,v=_parts(t)
    if v or not cs:raise ValueError("须以高叶终结")
    f,q=cs[-1]
    return num(seq(t)[:-1]+((op.leading(f,replace(q,new)) if q else new.word()),))


def move_limit(t,v):
    """取更小非零闭价作为终末极限的近似。"""
    f=last_fee(t)
    if not v or ep.compare_cnf(v,f.last)>=0:raise ValueError("新末价应严格较小且为正")
    return replace(t,Fee(f.values[:-1]+(v,)))


def branch(d,t,n,*,check=True):
    """第 n 支上两个比较价格，BT 所需下标，以及是否直接相等。"""
    if type(n)is not int or n<0:raise ValueError("支数应为自然数")
    f=last_fee(t)
    s=seq(f.last)
    if s[-1]:raise ValueError("限价用 move_limit")
    p=f.values[:-1]
    v=num(s[:-1])
    u=place(d,t,False)
    reading=_Reader(d,u[2:])
    reading.run()
    l=0
    while Fee(p+(v,)*(l+1)) in reading.roles:l+=1
    def slot(x):return replace(t,Fee(p+(v,)*(l+x+1)))
    left,right=slot(n),slot(n+1)
    q=n+l+1+int(not p and not v)
    exact=bool(v) or t==f.word()
    if check:
        from low.native_bt import bt_step
        from full import weak_y as wy
        result=wy.step(u,n,check=False)
        low=place(d,left,False)
        b=place(d,t,True)
        if bt_step(b,q)!=place(d,left,True) or bt_step(b,q+1)!=place(d,right,True):
            raise ArithmeticError("BT 上未能精确复原")
        if exact and result!=low or not exact and not low<result<place(d,right,False):
            raise ArithmeticError("Y 上的终末分支没有落在相应两点之间")
    return left,right,q,exact
