"""任一标准输入在单根直接树类中的邻界及最优短下界。"""
from __future__ import annotations

from dataclasses import dataclass
from .direct_words import Direct, read, valid, digits, terminal, dm, wy, bt_standard


def _tree(edges):
    """前序的 (母点, 次数) 对。只比较直接树，不解出中间 Y 数字。"""
    kids=[[] for _ in range(len(edges)+1)]
    for x,(p,d)in enumerate(edges,1):
        kids[p].append((d,x))
    def walk(x):
        a=tuple((d,walk(y))for d,y in kids[x])
        if any(t<v for t,v in zip(a,a[1:]))or any(s>=a for d,s in a):
            raise ValueError("不满足直接树次序")
        return a
    def decode(a,V):
        S=()
        for e,u in a:
            w=digits(V,e)
            f=decode(u,w)
            h=tuple(q for q in S if q[0]>w)
            if f>h:
                if h!=S or f[:len(h)]!=h:raise ValueError
                S=f
            else:
                S+=((w,f),)
        return S
    return Direct(decode(walk(0),()))


def _candidates(edges):
    p=len(edges)
    yield p
    while p:
        p=edges[p-1][0]
        yield p


def _trial(edges,p,t):
    try:return _tree(edges+((p,t),))
    except ValueError:return None


def _digit_bound(p,edges,hi):
    for r,t in reversed(edges):
        if r==p:return t
    return hi


def _upper_y(x):
    """每个可能首差处，只试验不小于目标的最小单对。"""
    if len(x)<2:return Direct(())
    cols=wy.encode(x,check=False)
    edges=()
    best=None
    bound=max(0,x[1]-1)if len(x)>1 else 0
    for j,c in enumerate(cols[1:],1):
        exact=None
        k=wy.bad_root(c)
        for p in _candidates(edges):
            if p<k:break
            if any(c[p+1:]):continue
            if p<len(c) and c[p]>=wy.extend((),p,0):
                # 同一 p 的表只按 c[p] 比较。若相等再核对更早的入边。
                lo=wy.degree(c[p])
            else:lo=0
            upper=_digit_bound(p,edges,bound)
            for t in (lo,lo+1):
                if t>upper:break
                h=cols[p]+(wy.extend((),p,t),)+((),)*(j-p-1)
                if h[::-1]<c[::-1]:continue
                a=_trial(edges,p,t)
                if a is not None:
                    if h==c:
                        exact=(p,t)
                        if j+1<len(cols):continue
                    if best is None or a.rows<best.rows:best=a
                break
        if exact is None:break
        edges+=(exact,)
    if best is None:raise ArithmeticError("缺少直接树上界")
    return best


def _upper_b(x):
    if len(x)<2:return Direct(())
    bound=1+len(x[1][0][1])if x[1] else 0
    best=None
    for j in range(1,len(x)+1):
        c=x[j]if j<len(x)else ()
        start=c[0][0]if c else 0
        for p in range(start,j):
            v=tuple(len(h)for r,h in x[p])
            words={v+(0,)}
            if c and c[0][0]==p:
                u=()
                for i in range(len(c)+1):
                    hi=u[-1]if u else bound
                    for e in range(hi+1):
                        words.add(u+(e,))
                        words.add(u+(e,0))
                    if i==len(c):break
                    r,h=c[i]
                    if r!=p or h!=dm._L(j,len(h)):break
                    u+=(len(h),)
            for w in words:
                if w<=v:continue
                for live in (False,True):
                    if live:
                        q=tuple((p,dm._L(j,e))for e in w)
                        suffix=(q,terminal(w+(0,),j,j+1))
                    else:suffix=(terminal(w,p,j),)
                    if j<len(x)and suffix[0]<=c:continue
                    b=x[:j]+suffix
                    if best and best[0]<=b:continue
                    z=read(b,True)
                    if z is not None:best=(b,z)
    if best is None:raise ArithmeticError("缺少直接树上界")
    return best[1]


@dataclass(frozen=True)
class Bracket:
    source:tuple
    bt:bool
    above:Direct
    greatest:Direct|None

    @property
    def exact(self):
        return self.greatest is not None and self.above==self.greatest

    @property
    def cofinal(self):
        return bool(self.source)and self.greatest is None

    def lower(self,width):
        """所有 Y 宽度 ≤width 且不超过输入的直接树中的最大值；空集返回 None。"""
        if type(width)!=int or width<0:raise ValueError("需要非负宽度")
        if not self.source or not width:return None
        edges=()
        obj=Direct(())
        hi=self.above.rows[0][0][0]if self.above.rows else 0
        for _ in range(width-1):
            found=False
            for p in _candidates(edges):
                l=-1
                r=_digit_bound(p,edges,hi)+1
                while l+1<r:
                    m=(l+r)//2
                    z=_trial(edges,p,m)
                    if z is not None and (z.rows<self.above.rows or self.exact and z==self.above):
                        l=m
                    else:r=m
                if l>=0:
                    edges+=((p,l),)
                    obj=_tree(edges)
                    found=True
                    break
            if not found:break
        return obj


def bounds(t,bt=False,*,check=True):
    """单根直接类的最小上界、最大下界（存在时）和任意宽度的最佳下界。"""
    t=tuple(t)
    if check and not (bt_standard(t)if bt else wy.standard(t)):
        raise ValueError("输入须为目标域内的真标准项")
    end=next((i for i,c in enumerate(t[1:],1)if c==(()if bt else 1)),len(t))
    greatest=read(t[:end],bt)
    above=greatest if end==len(t)and greatest is not None else (_upper_b(t)if bt else _upper_y(t))
    return Bracket(t,bt,above,greatest)


@dataclass(frozen=True)
class Point:
    y:tuple
    b:tuple
    attained:bool
    offset:int|None=None

    def at(self,bt=False):
        return self.b if bt else self.y


def _edges(direct):
    from .direct_words import split
    data=[]
    def walk(rows,v,p):
        if not rows:return
        a,j,k,t=split(v,rows)
        walk(rows[:j],v,p)
        if k>j:
            data.append((p,t))
            walk(rows[:k],a,len(data))
        for w,u in rows[k:]:
            data.append((p,t))
            walk(u,a,len(data))
    walk(direct.rows,(),0)
    return tuple(data)


def _repeat(edges,p,n):
    r,t=edges[p-1]
    source=edges[p-1:]
    width=len(source)
    return edges+tuple((i+s*width if i>=p else i,d)for s in range(1,n+1)for i,d in source)


def _limit(above):
    """直接类没有最大下项时，计算两边在完整标准序里的上确界。"""
    from low.native_bt import _copy,bt_step
    edges=_edges(above)
    p,t=edges[-1]
    if not p or t:raise ArithmeticError("该上界不产生一个无最大元的直接树切口")
    past=edges[:-1]
    # 用 p 的一枚同次叶同胞填末位，再在原生数字增加一。
    before=_tree(past+(past[p-1],)).y()
    y=before[:-1]+(before[-1]+1,)
    k=1
    u=_tree(_repeat(past,p,k)).bt()
    v=_tree(_repeat(past,p,k+1)).bt()
    width=len(v)-len(u)
    if width<=0 or v[:len(u)]!=u:raise ArithmeticError("周期没有稳定")
    x=len(u)-width
    if _copy(u[x:],x,width)!=v[len(u):]:
        raise ArithmeticError("相邻块并非同一平移")
    while x>width and _copy(u[x-width:x],x-width,width)==u[x:x+width]:
        x-=width
    b=u[:x+width]+(((x,()),),)
    if bt_step(b,(len(v)-x-width)//width)!=v:
        raise ArithmeticError("裸父没有复制要求的末块")
    offset=int(b[:-1]!=_tree(past).bt())
    return Point(y,b,False,offset)


def supremum(interval):
    """不超过输入的直接树全体，在各自完整标准序里的上确界。"""
    if not interval.source:return Point((),(),False)
    if interval.greatest is not None:
        z=interval.greatest
        return Point(z.y(),z.bt(),True)
    return _limit(interval.above)


def translate(t,bt=False,*,check=True):
    """在直接项、其下方上确界及这些项的标准独立和上作精确读写。"""
    from full.blocks import split_bt,split_y,pack_bt,pack_y
    entries=split_bt(t,check=check)if bt else split_y(t,check=check)
    out=[]
    for x in entries:
        q=bounds(x,bt,check=False)
        z=supremum(q)
        if z.at(bt)!=x:raise ValueError("分量严格夹在直接树的两个界之间")
        out.append(z.at(not bt))
    return pack_y(out)if bt else pack_bt(out)


@dataclass(frozen=True)
class SumBounds:
    below:Point
    above:Point

    @property
    def exact(self):
        return self.below.attained


def components(t,bt=False,*,check=True):
    """取有限不增直接分量和类的完整上确界及最小上项。"""
    from full.blocks import split_bt,split_y,pack_bt,pack_y
    entries=split_bt(t,check=check)if bt else split_y(t,check=check)
    y=[];b=[]
    for x in entries:
        q=bounds(x,bt,check=False)
        if q.exact:
            y.append(q.above.y())
            b.append(q.above.bt())
        else:
            z=supremum(q)
            left=Point(pack_y(y+[z.y]),pack_bt(b+[z.b]),False,z.offset)
            right=Point(pack_y(y+[q.above.y()]),pack_bt(b+[q.above.bt()]),True)
            return SumBounds(left,right)
    d=Point(pack_y(y),pack_bt(b),True)
    return SumBounds(d,d)
