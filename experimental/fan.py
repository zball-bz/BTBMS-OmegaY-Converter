"""同根任意长度的可读地址表。每个先前组的末位都可作后续地址的一对。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement
from full import grades as gr, weak_y as w
bare=gr.BARE


def plus(a,i,k):return w.extend(a,i,k)
def prefix(a):return a[:-2]+(w.END,)if len(a)>2 else ()
def L(k):return ((k,-1),)
def Ls(ks):return tuple((k,-1)for k in ks)
def K(k,g):return ((k,g),)
def opt(k):return L(k)if k else ()
def rename(h,ends):return tuple((0,ends[x],u)for _,x,u in h[:-1])+(w.END,)if h else ()


@dataclass(frozen=True,order=True)
class Pack:
    stem:tuple[tuple[int,int],...]
    tail:tuple[int,...]=()

    @property
    def root(self):return self.stem[-1][0]
    @property
    def j(self):return self.stem[-1][1]
    @property
    def width(self):return len(self.tail)or 1

    def label(self):
        return '.'.join(str(r)+','+str(j)for r,j in self.stem)+('+'+','.join(map(str,self.tail)) if self.tail else '')


@dataclass(frozen=True)
class Frame:
    prior:tuple
    amount:tuple
    full:bool

    def total(self):
        j=w.degree(self.prior)
        return self.amount+(L(j) if self.full else opt(j))

    def lead(self,last):
        j=w.degree(self.prior)
        assert j>0
        anchored=self.full or w.root(self.prior)<last
        return self.amount+(K(j-1,last) if anchored else ())+opt(j-1)


def bound(data,prev,r):
    """扩展一个地址前缀，返回有效最高次数、此前费用及最高次数是否可取。"""
    first,accounts,_,fees,ends,starts=data
    if prev is None:
        if r!=0:raise ValueError("首号须为 0")
        return w.degree(first),(),True
    if not w.root(prev.prior)<r<len(ends):
        raise ValueError("所引组号越界或不递增")
    a=accounts[r]
    if w.root(a)==r and prefix(a)==prev.prior:
        return w.degree(a),fees[r-1][:-1],True
    if a<prev.prior:raise ValueError("先前组位没有这条前缀")
    return w.degree(prev.prior),prev.amount,False


def extend(data,prev,r,j):
    k,B,closed=bound(data,prev,r)
    if type(j)is not int or j<0 or j>k or j==k and not closed:
        raise ValueError("次数或支撑越界")
    u=plus(()if prev is None else prev.prior,r,j)
    return Frame(u,B if j==k else B+K(k-1,r),j==k)


def trail(data,stem):
    f=None
    for r,j in stem:
        if type(r)is not int:raise ValueError("组号必须为自然数")
        f=extend(data,f,r,j)
        yield f


def follow(data,q):
    first,acts,charges,fees,ends,starts=data
    if not q.stem:raise ValueError("空地址无本族支付")
    t=q.tail;j=q.j
    f=tuple(trail(data,q.stem))[-1]
    if any(type(e)is not int or not 0<=e<j for e in t) or any(a<b for a,b in zip(t,t[1:])):
        raise ValueError("组内次数应非增并严格低于本层次数")
    if not t and f.prior==first:raise ValueError("禁止完整最高边")
    if f.prior>acts[-1]:raise ValueError("起价过高，应与前一自付组合并或先降低")
    m=len(fees)
    E=f.lead(m)+Ls(t) if t else f.total()
    if fees and E>fees[-1]:raise AssertionError((q,fees,E))
    J=rename(f.prior,ends);x=len(charges)
    if t:
        acts+=(plus(f.prior,m+1,t[-1]),)
        charges+=tuple(plus(J,x+a,k)for a,k in enumerate(t,1))
    else:
        acts+=(f.prior,)
        charges+=(J,)
    return first,acts,charges,fees+(E,),ends+(x+q.width,),starts+(J,)


def zero(d):
    first=plus((),0,d+1)
    return first,(first,),(),(),(0,),()


@lru_cache(maxsize=4096)
def parse(d,parts):
    result=zero(d)
    for q in parts:
        result=follow(result,q)
    return result


def choices(data,want=None):
    """枚举真实可选地址，给定 BT 费用时只查出现过的次数及其紧邻。"""
    number=len(data[3])
    js={0,1}
    if want is not None:
        for k,r in want:js.update((k,k+1))
    stack=[((),None)]
    while stack:
        stem,f=stack.pop()
        for r in ((0,) if f is None else range(w.root(f.prior)+1,number+1)):
            try:t,B,above=bound(data,f,r)
            except ValueError:continue
            for j in (range(t+1)if want is None else js|{t}):
                if j>t or j==t and not above:continue
                z=extend(data,f,r,j)
                if want is not None and want[:len(z.amount)]!=z.amount:continue
                v=stem+((r,j),)
                if z.prior<=data[1][-1]:yield v,z
                if j and r<number and (want is None or len(want)>len(z.amount)):
                    stack.append((v,z))


def parse_fee(data,want):
    cases=[]
    for stem,f in choices(data,want):
        if f.prior!=data[0] and f.total()==want:cases.append(Pack(stem))
        if not w.degree(f.prior):continue
        lead=f.lead(len(data[3]))
        if len(want)<=len(lead) or want[:len(lead)]!=lead:continue
        t=want[len(lead):]
        if any(r>=0 or k<0 or k>=w.degree(f.prior)for k,r in t):continue
        if any(a<b for a,b in zip(t,t[1:])):continue
        cases.append(Pack(stem,tuple(k for k,_ in t)))
    if len(cases)>1:raise AssertionError((data,want,cases))
    return cases[0]if cases else None


def col(W,p,g):
    x=g+1
    return tuple((g,(j,(((x,bare),(p+t,bare)),)if t>=0 else ()))for j,t in W)


def letter(c):
    return tuple((j,-1 if not body else body[0][1][0])for a,(j,body)in c)


@dataclass(frozen=True)
class Fan:
    d:int
    parts:tuple[Pack,...]

    def __post_init__(self):
        if type(self.d)is not int or self.d<0 or not self.parts:raise ValueError("需要非负档和非空表")
        parse(self.d,self.parts)

    @property
    def data(self):return parse(self.d,self.parts)
    @property
    def m(self):return len(self.parts)
    @property
    def ends(self):return self.data[4]
    @property
    def width(self):return self.ends[-1]
    @property
    def top(self):
        q=self.parts[0]
        return q.tail if q.stem==((0,self.d+1),) else ()
    @property
    def cap(self):return K(self.d,0)+opt(self.d)+Ls(self.top)+L(0)
    @property
    def fees(self):return self.data[3]

    def layout(self,p=0):
        return tuple(w.moved(h,0,p)for h in self.data[2])

    def table(self):
        b=(plus((),0,self.d+1),)+self.layout()
        return tuple(b[:i] for i in range(len(b)+1))

    @lru_cache(maxsize=2048)
    def y(self):return w.decode(self.table())

    def fee(self,p,s):return col(self.fees[s-1],p,p+s)

    @lru_cache(maxsize=2048)
    def rows(self,p=0):
        cols=[col(self.cap,p,p)]
        if not (self.top and self.m==1):
            for s in range(1,self.m+1):
                g=p+s;c=self.fee(p,s)
                t=gr.rest(cols[-1],g,c,g+1)
                cols.append(c+gr._move((t,),lambda v:v+int(v>=g))[0])
        return tuple(cols)

    def form(self):return ((),)+self.rows()
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def code(self,n):
        if self.top and self.m==1:raise ValueError("最高档单组使用一列公式")
        if type(n)is not int or n<0:raise ValueError("支号无效")
        out=[()]
        for i in range(n+1):
            a=self.rows(i*(self.m+1));out+=a[:-1]
            if i<n:out.append(a[-1][:-1])
        return tuple(out)

    @classmethod
    def read_table(cls,a):
        if len(a)<3:return None
        d=w.degree(a[1][0])-1
        src=a[-1]
        old={0:0};i=1;out=[]
        while i<len(src):
            u=src[i]
            if not u:return None
            if w.root(u)==i:
                J=prefix(u)
                if not J:return None
                k=i+1
                while k<len(src)and src[k] and w.root(src[k])==k and prefix(src[k])==J:k+=1
                tail=tuple(map(w.degree,src[i:k]))
            else:J=u;tail=();k=i+1
            if not J or any(r not in old for _,r,_ in J[:-1]):return None
            out.append(Pack(tuple((old[r],j)for _,r,j in J[:-1]),tail))
            old[k-1]=len(out)
            i=k
        try:v=cls(d,tuple(out))
        except ValueError:return None
        return v if a==v.table()else None

    @classmethod
    def read_form(cls,f):
        if len(f)<2 or f[0]or not f[1]:return None
        cap=letter(f[1]);d=cap[0][0]
        if len(f)==2:
            t=tuple(k for k,_ in cap[1+int(d>0):-1])
            if not t:return None
            try:v=cls(d,(Pack(((0,d+1),),t),))
            except ValueError:return None
            return v if f==v.form()else None
        result=();data=zero(d)
        for i,c in enumerate(f[2:],1):
            want=letter(tuple((a,h)for a,h in c if a==i))
            q=parse_fee(data,want)
            if q is None:return None
            if data[3] and want>data[3][-1]:return None
            data=follow(data,q)
            result+=(q,)
        v=cls(d,result)
        return v if f==v.form()else None

    @classmethod
    def read(cls,bt,t):
        try:return cls.read_form(gr.encode(t,check=False)) if bt else cls.read_table(w.encode(t,check=False))
        except (IndexError,ValueError):return None

    def label(self):return '/'.join((str(self.d),*(p.label()for p in self.parts)))
    @classmethod
    def parse(cls,s):
        d,*ps=s.strip().replace('，',',').split('/')
        def read(t):
            a,slash,b=t.partition('+')
            return Pack(tuple(tuple(map(int,u.split(',')))for u in a.split('.')),tuple(map(int,b.split(',')))if b else ())
        return cls(int(d),tuple(read(t)for t in ps))


def convert(bt,t):
    q=Fan.read(bt,t)
    if q is None:raise ValueError("不在所用地址表族")
    return q.at(not bt)


def samples(D=2,L=2,M=3,novel=False):
    def visit(d,f,out):
        if out and (not novel or any(len(z.stem)+int(bool(z.tail))>=3 for z in out)):
            yield Fan(d,out)
        if len(out)<M:
            for stem,z in choices(f):
                j=stem[-1][1]
                for width in range(L+1):
                    if not width and z.prior==f[0]:continue
                    for t in combinations_with_replacement(range(j-1,-1,-1),width):
                        p=Pack(stem,t)
                        yield from visit(d,follow(f,p),out+(p,))
    for d in range(D+1):yield from visit(d,zero(d),())


def run(D=2,L=2,M=3,novel=0):
    from low.native_bt import bt_step
    from full.embedding import bt_standard
    seen={}
    for v in samples(D,L,M,novel):
        y,b=v.y(),v.bt()
        assert w.standard(y)and bt_standard(b),(v,y,b)
        assert v==Fan.read(True,b)==Fan.read(False,y)==Fan.parse(v.label()),(v,Fan.read(True,b),Fan.read(False,y))
        assert y not in seen,(v,seen[y])
        seen[y]=b
        if not (v.top and v.m==1):
            for n in range(3):assert gr.decode(v.code(n))==bt_step(b,n)
    seq=sorted(seen)
    for a,b in zip(seq,seq[1:]):assert seen[a]<seen[b],(a,b,Fan.read(False,a),Fan.read(False,b))
    return len(seen)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
