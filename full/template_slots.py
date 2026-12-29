"""各槽都允许开价的单列下标。开价相互嵌套时按实际登记表换号。"""
from __future__ import annotations
from functools import lru_cache
from low.native_bt import _copy
if __package__:
    from . import template_recursive as tr
else:
    import template_recursive as tr
ph,rp,op,sx,ep,zz=tr.ph,tr.rp,tr.op,tr.sx,tr.ep,tr.zz
wy=ph.wy
A,Name,high,bare,old=tr.A,tr.Name,tr.high,tr.bare,tr.old
NONE=ph.NONE
opened,support=tr.opened,tr.support
seq,num=op.seq,op.num


def _first(f):
    return next((i for i,(c,v)in enumerate(f.values) if opened(v)),None)


def reserve(f):
    i=_first(f)
    return ph.Fee(f.values if i is None else f.values[:i]+((f.values[i][0]+1,()),))


def _check(d,t):
    if type(d)is not int or d<1 or not t:raise ValueError("正档和首价不能为空")
    done=set()
    def visit(x,bound):
        if not ep.valid_cnf(x):raise ValueError("请输入康托尔正规式")
        for a,f in ep.leaves(x):
            if not a:
                if type(f)is not int or f<0:raise ValueError("低名不是自然数下标")
                continue
            if a!=1 or not isinstance(f,Name):raise ValueError("非本表的高名")
            if bound is not None and not f<bound:raise ValueError("高名没有下降")
            if f in done:continue
            for i,(k,v) in enumerate(f.values):
                if type(k)is not int or not 0<=k<d:raise ValueError("付款次数越界")
                if i and ph.cmp(f.values[i-1],(k,v))<0:raise ValueError("同列价格上升")
                visit(v,f)
            done.add(f)
    visit(t,None)


@lru_cache(maxsize=2048)
def _base(path,k,D,track):
    a,p,y,t=ph._base(path)
    s=k-1
    g=ph.G(s,D)
    c=a[s]+(g,)*(len(y)-s)
    for grade in track:
        value,profile=ph._save(a,p,y,c)
        pos=len(a)
        a,p,y=a+(c,),p+(profile,),y+(value,)
        c=c+(wy.extend(g,pos,grade),)
    value,profile=ph._save(a,p,y,c)
    return a,p,y,c,value,profile,g


@lru_cache(maxsize=8192)
def _low(path,k,D,track,c):
    a,p,y,t,value,profile,g=_base(path,k,D,track)
    return profile.mass(wy.extend(g,len(y),c))


@lru_cache(maxsize=4096)
def _end(path,k,D,track,c):
    a,p,y,t,value,profile,g=_base(path,k,D,track)
    w=wy.extend(g,len(y),c)
    C=tuple(min(v,p[i].floor(w))for i,v in enumerate(t))+(w,)
    z,q=ph._save(a+(t,),p+(profile,),y+(value,),C)
    return z-value,q.mass(w)


def _correction(path,k,D):
    if D>1:return 0
    return ph._gap(path,k,D)[0]-tr._first(path,k,D)-1


def _payload(v):
    if opened(v) or not v:return v
    return v[1:] if all(q==()for q in seq(v)) else v


def _unpayload(t):
    return ((),)+t if all(q==()for q in seq(t)) else t


class History(tr.History):
    def highest(self):return ph.Fee(((self.d,()),))

    def degree_bound(self,k):return self.d

    def payment_end(self):return ph._frame(self.d,self.path)[2]

    def info(self,i):
        trail=[]
        while self.events[i].kind=='more':
            trail.append(self.events[i].arg[0])
            i=self.events[i].parent
        k,D,_=self.events[i].arg
        return k,D,tuple(reversed(trail))

    def add(self,e):
        path=e.path
        if e.kind=='point' and e.arg[2]==4:
            k,D,_=e.arg
            v=(self.at[e.parent]+tr._first(path,k,D)+1,)
        elif e.kind in ('more','pay','finish','group'):
            idx=e.parent
            k,D,trail=self.info(idx)
            x=self.at[idx]
            if e.kind=='more':
                c,paid,last=e.arg
                a=_low(path,k,D,trail,c)
                correction=_correction(path,k,D) if last else 0
                v=(x+(2*a+1 if paid else a)-correction,)
            elif e.kind=='pay' or e.kind=='group':
                a=_low(path,k,D,trail,e.arg)+1
                v=(x+a if e.kind=='pay'else x+2*a,)
            else:
                u,r=_end(path,k,D,trail,e.arg)
                z=x+u
                v=(z,z+r,z+2*r,z+2*r+u+1)
        else:return super().add(e)
        if self.source is not None and self.source[len(self.out):len(self.out)+len(v)]!=v:
            raise ValueError("多笔的数字没有还原")
        self.start.append(len(self.out))
        self.at.append(v[0]);self.out.extend(v);self.events.append(e)
        return len(self.events)-1

    def reach(self,h):
        k=next((i for i in range(2,len(self.roles))if self.roles[i]>=h),len(self.roles))
        while True:
            q=len(h.values)-1
            while q and h.prefix(q) not in self.roles:q-=1
            if q+1==len(h.values):
                if h==self.highest() or k<len(self.roles) and self.roles[k]==h:return k
            b=self.emit('point',(k,0,0),self.parents[-1])
            self.register(k,h.prefix(q+1),b)
            if q+1<len(h.values):k+=1

    def groups(self,t,c,last):
        if not t:return
        ops=list(rp._ops(t))
        end=max(i for i,(key,f)in enumerate(ops)if key!='pop')
        for i,(kind,v)in enumerate(ops):
            if last and i>end:break
            if kind=='pop':self.parents.pop()
            elif kind=='component':
                self.parents.append(self.emit('group',c,self.parents[-1]))
            elif kind=='tail':self.emit('tail',v,self.parents[-1])
            else:self.high(v,last and i==end)

    def high(self,f,last):
        i=_first(f)
        if i is None:return super().high(f,last)
        if i+1==len(f.values):
            d,v=f.last
            if last and v==A:return super().high(f,last)
            k=self.reach(reserve(f))
            x=self.emit('point',(k,d+1,3 if v==A else 2),self.parents[-1])
            self.parents.append(x)
            if v!=A:self.write_body(v,True,last)
            return
        vs=f.values[i:]
        D=vs[0][0]+1
        k=self.reach(reserve(f))
        if last and vs==((D-1,A),NONE):
            self.emit('point',(k,D,4),self.parents[-1])
            return
        depth=len(self.parents)
        first=vs[0][1]==A
        x=self.emit('point',(k,D,0 if first else 2),self.parents[-1])
        self.parents.append(x)
        j=int(first)
        while j<len(vs):
            c,v=vs[j]
            x=self.parents[-1]
            if v:
                if j:self.emit('pay',c,x)
                self.groups(_payload(v),c,last and j+1==len(vs))
            elif j+1==len(vs) and c:self.emit('finish',c,x)
            if j+1<len(vs):
                arg=(c,bool(v),last and j+2==len(vs) and vs[-1]==NONE)
                self.parents.append(self.emit('more',arg,self.parents[-1]))
            j+=1
        del self.parents[depth+1:]


def install(bt,d,t):
    _check(d,t)
    if bt:return (op.dc.HEAD,)+_copy(zz.single(d-1,*rp._forest(t))[1:],0,1)
    if t==A:return rp.ll.unit(d,2)
    if not opened(t):return op.install(False,d,t)
    return History(d).write(t)


class Reader(History,tr.Reader):
    def outside(self,depth):
        u=self.parents[depth]
        e=self.events[u]
        k,D,_=e.arg
        return self.head() is None or self.head()<=self.at[u]+ph._gap(self.path,k,D)[0]

    def pay(self,c):
        self.emit('pay',c,self.parents[-1])
        xs=[]
        while True:
            pos=self.parents[-1]
            k,D,trail=self.info(pos)
            q=_low(self.path,k,D,trail,c)
            if self.head()!=self.at[pos]+2*(q+1):break
            self.parents.append(self.emit('group',c,pos))
            xs.append(self.inside())
            self.parents.pop()
        return _unpayload(num(tuple(xs)))

    def more(self,c,paid,depth):
        if self.outside(depth):return False
        last=len(self.out)+1==len(self.source)
        self.parents.append(self.emit('more',(c,paid,last),self.parents[-1]))
        return True

    def extra(self,role):
        depth=len(self.parents)-1
        pos=self.parents[-1]
        k,D,_=self.info(pos)
        F=self.at[pos]+_low(self.path,k,D,(),D-1)+1
        prefix=role.values[:-1]
        vs=[(D-1,A)]
        if self.head()==F:
            v=self.pay(D-1)
            if ep.compare_cnf(v,A)>0:vs=[]
            vs.append((D-1,v))
            if not self.more(D-1,True,depth):return Name(prefix+tuple(vs))
        while True:
            if self.outside(depth):
                vs.append(NONE)
                break
            pos=self.parents[-1]
            k,D,trail=self.info(pos)
            delta=self.head()-self.at[pos]
            last=len(self.out)+1==len(self.source)
            correction=_correction(self.path,k,D) if last else 0
            lo,hi=0,D
            while lo+1<hi:
                mid=(lo+hi)//2
                if _low(self.path,k,D,trail,mid)<=delta:lo=mid
                else:hi=mid
            h=_low(self.path,k,D,trail,lo)
            if delta==h-correction:
                vs.append((lo,()))
                self.more(lo,False,depth)
                continue
            if delta!=h+1:raise ValueError("续槽首笔不合格")
            if not last and self.source[len(self.out)+1]>self.head()+delta:
                if lo+1>=D:raise ValueError("尾纯次过高")
                vs.append((lo+1,()))
                self.emit('finish',lo+1,pos)
                break
            v=self.pay(lo)
            vs.append((lo,v))
            if not self.more(lo,True,depth):break
        del self.parents[depth+1:]
        return Name(prefix+tuple(vs))

    def child(self):
        while True:
            x=self.head()
            u=self.parents[-1]
            gap=x-self.at[u]
            last=len(self.out)+1==len(self.source)
            mode=None
            for k in range(2,len(self.roles)+1):
                virtual=k==len(self.roles)
                role=self.highest() if virtual else self.roles[k]
                d,v=role.last
                if last:
                    if ph._gap(self.path,k,0,True)[0]==gap:
                        self.emit('point',(k,0,-1),u)
                        return (Name(self.roles[k-1].values+(NONE,)) if k>2 else Name()).word()
                    if d and not v and tr._first(self.path,k,d)+1==gap:
                        self.emit('point',(k,d,4),u)
                        return Name(role.values[:-1]+((d-1,A),NONE)).word()
                    continue
                future=self.source[len(self.out)+1]
                if d and not v and tr._first(self.path,k,d)==gap and (
                        not virtual or d>1 or future>=self.payment_end()):
                    mode=3;break
                if gap==ph._gap(self.path,k,d)[0] and (
                        d or future>=self.payment_end()):
                    if d and not v:
                        a=ph._gap(self.path,k,d)[1]
                        z=len(self.out)+1
                        if self.source[z:z+3]==(x+a,x+2*a,x+2*a+gap+1):
                            if virtual:raise ValueError("不能使用虚拟上端纯次")
                            mode=1
                        else:mode=2
                    else:mode=0
                    break
                if gap==ph._gap(self.path,k,0)[0]:break
            else:raise ValueError("无对应增量")
            if mode is not None:
                i=self.emit('point',(k,d,0 if mode==2 else mode),u)
                self.parents.append(i)
                if mode==2:f=self.extra(role)
                elif mode==3:f=tr._open(role,A)
                else:f=Name(role.values)
                t=self.inside()
                self.parents.pop()
                return op.leading(f,t)
            if k<3:raise ValueError("早于空下标")
            b=self.emit('point',(k,0,0),u)
            if len(self.source)==len(self.out)+3:
                z,y,t=self.source[-3:]
                p=self.path[:k-3]
                degree=z-ph._slot(p,0)[0]
                if 0<degree<=self.degree_bound(k) and y==ph._slot(p,degree-1)[3] and t==y+3:
                    self.emit('last',(k,degree))
                    return self._end(k,degree).word()
            f,stop=self.choice(k)
            if stop:
                self.emit('selector',f.last,path=self.path[:k-3])
                return Name(f.values).word()
            self.register(k,f,b)


def project(bt,h):
    if bt:
        w=((),)+_copy(h[1:],1,-1)
        if len(w)!=2 or len(w[1])!=1:raise ValueError("非单根单价")
        k,es,v=zz.split(w)
        d,t=k+1,tr._asprice(es,v)
    else:
        if len(h)<2 or h[0]!=4:raise ValueError("实头起点不合格")
        d=h[1]-8
        if h==rp.ll.unit(d,2):t=A
        elif h<rp.ll.unit(d,2):_,t=op.project(False,h)
        else:t=Reader(d,h).body(False)
    if install(bt,d,t)!=h:raise ValueError("回写不同")
    return d,t


def atom(bt,h):
    try:return install(not bt,*project(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):pass
    try:return op.anchor(not bt,op.is_anchor(bt,h))
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise sx.Missing(bt,h) from None


def translator(bt,*,check=True):
    return sx.Translator(bt,atom,check=check)


def place(d,t,bt):
    h=install(bt,d,t)
    return ((),)+_copy(h[1:],1,-1) if bt else (1,2)+h


def compact(d,t):
    from full import grades
    _check(d,t)
    ds=sorted({0,d-1,*tr._degrees(t)})
    positions={r:i for i,r in enumerate(ds)}
    return ph._grade(grades.encode(place(positions[d-1]+1,tr._terms(t,positions),True),check=False),ds)


def read_compact(g):
    from full import grades,grade_order
    ds=sorted({0}|{x//2 for x in grade_order.marks(g)})
    positions={r:i for i,r in enumerate(ds)}
    w=grades.decode(ph._grade(g,positions))
    h=(op.dc.HEAD,)+_copy(w[1:],0,1)
    k,v=project(True,h)
    d,t=ds[k-1]+1,tr._terms(v,ds)
    if compact(d,t)!=g:raise ValueError("整列下标不合格")
    return d,t


def branch(d,t,n,*,check=True):
    """最深的终末带闭价时给出第 n 支两端。"""
    if type(n)is not int or n<1:raise ValueError("支数从 1 开始")
    steps=tr.terminal(t)
    z,f=steps[-1]
    c,V=f.last
    if seq(V)[-1]:raise ValueError("末端须为后继")
    w=num(seq(V)[:-1])
    key=(c,w)
    p=f.values[:-1]
    y=place(d,t,False)
    later=_first(f)
    if later is not None:
        repeat=0
        uncorrected=d==1 or f.values[later][0]>0
    else:
        reader=Reader(d,y[2:])
        reader.body(False)
        repeat=0
        while ph.Fee(p+(key,)*(repeat+1))in reader.roles:repeat+=1
        uncorrected=ph.Fee(f.values)>reader.roles[-1]
    j=n+repeat+int(not c or bool(w))
    q=j+int(not p and key==NONE)
    def position(i):
        g=rp.replace(z,Name(p+(key,)*i))
        return tr.change(steps[:-1],g)
    left,right=position(j),position(j+1)
    exact=bool(w) or not c and uncorrected
    if check:
        from low.native_bt import bt_step
        b=place(d,t,True)
        if bt_step(b,q)!=place(d,left,True) or bt_step(b,q+1)!=place(d,right,True):
            raise ArithmeticError("BT 第 n 支未精确还原")
        a=place(d,left,False)
        v=wy.step(y,n,check=False)
        if (exact and v!=a) or (not exact and not a<v<place(d,right,False)):
            raise ArithmeticError(("Y 第 n 支未被夹住",a,v,place(d,right,False)))
    return left,right,q,exact
