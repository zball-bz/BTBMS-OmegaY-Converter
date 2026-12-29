"""到 (1,4) 的多层收费候选。另有独立的逆编译器和逐位反查。见 multi_jump.md。"""
from full import embedding as emb
from full import weak_y as w
from low.native_bt import bt_step
from .ladder import _ends
from .single_jump import Uniform, _digits
from .self_rows import cap,normalize,scope
from full.fan import Inconsistent
from .reverse_multi import B_TOP, Y_TOP, compile_bt
from full.normal_y import normalize as standard

def need(expr,reason):
 if not expr: raise Inconsistent(reason)
class Multi(Uniform):
 """每一层以该列在当前标记以前的高事件数为索引。"""
 def __init__(self,y,check=True):
    self.y=tuple(y); self.N=N=len(y)
    self.end=_ends(y,True); self.until=_ends(y,False)
    self.parents=[];self.names=[];self.orig=[];self.mark=[]
    self.mus=[];self.level=[];self.width=[]
    self.main=set();self.rates={};self.busy=set()
    self.cover=[{} for i in y]
    A,profiles=w._unpack(y,check)
    self.threshold={}
    self.A=A
    self.rows=rows=w.rows(y,check=check)
    for i,row in enumerate(rows):
        t=len(row)
        if t and w.degree(row[-1][0]):
            t-=1
            h,q=row[-1]
            self.mark.append(q);self.orig.append(w.root(h))
        else:
            self.mark.append(-1);self.orig.append(-1)
        self.parents.append(tuple(q for h,q in row[:t]))
        names=[]
        mus=[]
        widths=[0]
        for k,(h,q) in enumerate(row):
            if w.degree(h):
                need(w.degree(h)==1,'出现了次数超过 1 的实事件')
                if q==row[0][1]:
                    if k==t:self.main.add(i)
                    name=(len(mus),q)
                    self.threshold[(i,name)]=w._save(profiles[:i],tuple(min(g,profiles[a].floor(h)) for a,g in enumerate(A[i])))
                    for j in range(i,self.end[i]):
                        self.cover[j][name]=(i,k==t)
                mus.append((w.root(h),q))
                widths.append(0)
                if k<t:names.append(None)
            else:
                names.append((len(mus),w.root(h)))
                widths[-1]+=1
        self.mus.append(tuple(mus));self.width.append(tuple(widths))
        self.level.append(len(mus)-int(t<len(row)))
        self.names.append(tuple(names))
    # 先收出所有可能被转成高度的私段，但暂不计算它们的语法。
    self.after={}; self.full=set();self.selfprice=set()
    for i in self.main:
        q=self.mark[i];stop=self.end[i];z=i+1
        sat=False;iso=False
        if z<stop and (self.same(i,z) and self.parents[z][-1]!=q or self.parents[z][1:2]==(i,)or self.active(z,0)):
            sat=True
        else:
            while z<stop and self.same(i,z) and self.parents[z][0]==i and self.parents[z][-1]==q:
                k=z+1;t=self.end[z]
                if self.parents[z][1:2]!=(q,) or self.active(z,0):
                    sat=True;break
                if iso:
                    sat=True
                    if k==t:z=t
                    break
                if k<t and len(self.parents[k])>1:
                    b=self.parents[k][1]
                    over=(len(self.parents[k])>2 or self.mark[k]>=0 or self.active(k,1) or k+1<t)
                    if b>q or b==q and over:sat=True;break
                    if b==q and z==i+1:iso=True
                z=t
        self.after[i]=z
        if sat:self.full.add(i)
        if sat or iso:self.selfprice.add(i)
    # 有后行的高事件自带 Δ。只有邻接的同一层末标才能转到前列。
    self.passive={};self.intrinsic=[0]*self.N;self.links={};self.high={};self.extra={};self.hidden=set()
    for x in range(N):
        if not self.mus[x]:continue
        z=self.after.get(x,x+1)
        if z>=N:continue
        if A[z][x]>=w.extend((),x,0):
            self.high[x]=z
            continue
        if self.mark[x]<0:continue
        d=self.level[x]
        if d<len(self.mus[z]) and self.mus[z][d][0]==self.orig[x] and d<self.level[z] and self.mus[z][d][1]<x:
            prefix=next(k for k,(h,r)in enumerate(rows[z]) if w.degree(h)and w.root(h)==self.orig[x])
            regular=all(p==x for h,p in rows[z][:prefix]) and A[z][x]>=w.extend(w.extend((),self.orig[x],1),x,0)
            back=x in self.main and x not in self.full and self.mus[z][d][1]<self.mark[x] and tuple(p for _,p in rows[z][:prefix])==(x,)+self.parents[x][1:]
            if regular or back:
                self.links[x]=z;self.passive[x]=prefix
            continue
        if self.orig[x]!=self.orig[z]:continue
        a=self.parents[x];b=self.parents[z]
        if all(j==x for j in b) and A[z][x]>=w.extend(w.extend((),self.orig[x],1),x,0):
            self.links[x]=z
        elif x in self.main and x not in self.full and self.mark[z]<self.mark[x] and b==(x,)+a[1:]:
            self.links[x]=z
    self.protected={i for i in self.selfprice if self.mark[i]!=self.orig[i]and(i in self.links or i in self.full)}
    targets=set(self.links.values())
    # 保护集合只会增大。每一轮若无新增保护点即可停。
    while True:
        self.hidden.clear()
        live=[N]*(N+1)
        for i in range(N-1,-1,-1):
            follow=live[self.after.get(i,i+1)]
            if i in targets and self.end[i]<=follow and i not in self.protected:
                self.hidden.add(i); live[i]=follow
            else:live[i]=i
        self.live=live
        self.extra.clear();self.rates.clear()
        cnt=len(self.protected)
        for i in range(N-1,-1,-1):
            if i in self.links or i in self.high:self.payload(i)
        if len(self.protected)==cnt:break

 def same(self,i,z):
    return self.mark[z]==self.mark[i] and self.level[i]==self.level[z]
 def active(self,x,r):
    key=self.names[x][r]
    if key is None:return True
    owner=self.cover[x].get(key)
    return owner is not None and (r+1<len(self.rows[x])or x+1<self.N and self.y[x+1]>=self.threshold[(owner[0],key)])
 def price(self,x,r):
    key=self.names[x][r]
    if key is None:return cap(self.N)
    if not self.active(x,r): return ()
    d,q=key
    if r+1==len(self.rows[x]) and x+1 in self.main and (self.level[x+1],self.mark[x+1])==key:
        h,full,after=self.rate(x+1)
        if not full and after==self.end[x+1]: self.hidden.add(x+1)
        return h
    owner,flex=self.cover[x][key]
    return self.K(q) if owner in self.busy or not flex else self.rate(owner)[0]

 def payload(self,x):
    if x in self.extra:return self.extra[x]
    q=self.rows[x][-1][1]
    if self.mark[x]>=0:
        i,a=self.cover[x][self.level[x],self.mark[x]]
        out=((q,()),) if i in self.full or not a else ()
    else:out=()
    if x in self.high:
        out=((q,cap(self.N)),)if self.mark[x]>=0 else ()
    elif x in self.links:
        z=self.links[x]
        if x in self.passive:
            extra=self.column(z,skip=self.passive[x])
            self.intrinsic[x]=len(extra)
            out+=extra
            self.extra[x]=out
            return out
        if self.mark[z]==x:
            out=((q,self.rate(z)[0]),)+self.payload(z)
        else:
            out+=self.payload(z)
        self.intrinsic[x]=self.intrinsic[z]
        if self.parents[z][1:2]==(x,):
            out=self.clamp(out,x,z)
    self.extra[x]=out
    return out

 def clamp(self,out,x,z):
    bound=self.K(x)
    for k,(r,h) in enumerate(out[:len(out)-self.intrinsic[x]]):
        if h>=bound:
            if h>bound or k+1<len(out):self.protected.add(z)
            self.intrinsic[x]=0;out=out[:k]+((r,cap(self.N)),);break
    return out
 def column(self,x,skip=0):
    slots=[]
    def pay(a,h):
        while slots and slots[-1][0]==a and slots[-1][1]<h:slots.pop()
        slots.append((a,h))
    for r in range(skip,len(self.parents[x])):
        pay(self.parents[x][r],self.price(x,r))
    if self.mark[x]>=0 and self.cover[x][self.level[x],self.mark[x]][0]in self.busy:
        pay(self.mark[x],())
    elif self.mark[x]>=0 or x in self.high:
        for a,h in self.payload(x):pay(a,h)
    return tuple(slots)

 def _fold(self,i):
    a=self.mark[i];j=i+1
    if i in self.full:return self.K(a),True,self.after[i]
    body=[];positive=False
    while j<self.after[i]:
        k,t=j+1,self.end[j]
        positive |= k<t
        if k<t and len(self.parents[k])>1:
            q=self.parents[k][1]
            charge=((q,()),)if q==a else self.column(k,skip=1)
            head=((self.N,()),)+self._attach(charge,self.N+1+len(body),{})
            tail=self.emit(j,t,offset=len(body),omit=self.folded_leaf(k))
            body.append(head);body.extend(tail[1:])
        else:
            body.extend(self.emit(j,t,offset=len(body)))
        j=t
    if not positive:body.append(((self.N,()),))
    h=scope(tuple(body),self.N)
    return h,False,j

def predict(y,*,check=True):
    y=tuple(y)
    if y>Y_TOP:
        raise ValueError("超出多次一阶高标段")
    if y==Y_TOP:
        return B_TOP
    t=normalize(Multi(y,check=check).raw())
    if check and (t>B_TOP or not emb.bt_standard(t)):
        raise Inconsistent("多高标候选未得到区间内的真标准项")
    return t

def invert_digits(b,*,budget=None):
    """仅用正向算法沿 Y 词逐位二分，不用直接逆编译器。"""
    return _digits(b,predict,Y_TOP,B_TOP,budget)

def invert(t,*,check=True):
    y=standard(compile_bt(t,check=check))
    if check and predict(y)!=t:
        raise Inconsistent("多高标段直接逆编译没有回到输入")
    return y

def verify_diagonal(m,n):
    """m ≥ 2，n ≥ 1，两层对角点和它的正支。"""
    if m<2 or n<1: raise ValueError("需要 m≥2 且 n≥1")
    y=w.step(Y_TOP,m)
    base=((),(((0,cap(1)),)*(m-1)+((0,(((1,()),),)),)))
    if predict(y)!=base or invert(base)!=y:
        raise Inconsistent("对角点不能往返")
    t=bt_step(base,n)
    sub=w.step(y,n)
    if predict(sub)!=t or invert(t)!=sub:
        raise Inconsistent("对角点的支不符")
    return sub,t
