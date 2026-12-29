"""weak magma ω-Y 的任意大次数计算，按次数的位长跳过一致段。

包括多对地址的读数、反读、标准性与原生步。见 polynomial_y.md。
"""
from __future__ import annotations
from bisect import bisect_left
from functools import lru_cache
from math import comb
from . import weak_y as wy
from . import mass_y as mt


@lru_cache(maxsize=512)
def chain(k):
    return tuple((1<<i)-1 for i in range(k))


def interpolate(k,d):
    # 第 k 列记录末位上的累计质量。用 0,…,m 做整数插值。
    m=k*(k+1)//2
    if d<=m:
        return mt.band(chain(k),0,d) if d else mt.identity(k+1)
    rows=[list(q) for q in mt.identity(k+1)]
    z=comb(d-1,m)*(-1 if m%2 else 1)
    for u in range(m+1):
        if u:
            z=-z*(d-u+1)*(m-u+1)//(u*(d-u))
        else:continue
        a=mt.band(chain(k),0,u)
        for i in range(1,k+1):
            for j in range(i):
                if a[i][j]:rows[i][j]+=a[i][j]*z
    return tuple(map(tuple,rows))


@lru_cache(maxsize=512)
def product(k,d):
    if d<0:raise ValueError("次数不得为负")
    if k==1:
        return ((1,0),(d,1))
    from .chain_mass import forward
    return forward(k,d)


def apply(matrix,v):
    return tuple(mt.act(row,v) for row in matrix)


def solve(matrix,v):
    u=list(v)
    for i in range(1,len(v)):
        u[i]-=sum(m*u[j] for j,m in enumerate(matrix[i][:i]) if m)
    return tuple(u)

@lru_cache(maxsize=32768)
def path(g,r):
    n=len(g)-1
    if r==n:return (r,)
    if not g[n]>>r&1:return ()
    reach=mt.event(g,r)[0]
    active=tuple(mt.each(g[n]&reach))+(n,)
    return active

class Profile(mt.Profile):
    def __init__(self,A,nums):
        super().__init__(A,nums)
        self.cuts={}
        for h in self.keys:
            for k,(_,r,d) in enumerate(h[:-1]):
                self.cuts.setdefault((h[:k],r),set()).add(d)
        self.table=tuple(A)

    def _compute(self,target=None,limit=None,strict=False):
        if self.maxD < 0 or (self.index < 10 and self.maxD <= 8):
            return super()._compute(target,limit,strict)
        i=self.index
        v=list(self.values)
        last=()

        def uniform(pre,r,a,b,index):
            # 开始时的数组为 v，各标记依次取次数 a,…,b-1。
            nonlocal last
            g=self.graphs[index]
            c=path(g,r)
            if not c:return False
            t=len(c)
            col=tuple(v[j]for j in c)+(v[-1],)
            initial=solve(product(t,a),col) if a else col

            def mass(k):
                return mt.act(product(t,k)[-1],initial)
            if target and mass(b)>=target:
                left,right=a,b
                while left+1<right:
                    j=(left+right)//2
                    if mass(j)>=target:right=j
                    else:left=j
                if left>a:
                    for u,n in zip(c+(-1,),apply(product(t,left),initial)):v[u]=n
                    last=pre+((0,r,left-1),wy.END)
                return walk(pre+((0,r,left),wy.END),r,left)
            for u,n in zip(c+(-1,),apply(product(t,b),initial)):v[u]=n
            last=pre+((0,r,b-1),wy.END)
            return False

        def series(pre,r,n):
            if not n:return False
            low=pre+((0,r,0),)
            if limit and low>limit:return True
            cuts=self.cuts.get((pre,r),set())
            if limit and limit[:len(pre)]==pre and limit[len(pre)][:2]==(0,r):
                cuts=cuts|{limit[len(pre)][2]}
            a=0
            for d in sorted(cuts):
                if d>=n:break
                h=pre+((0,r,d),wy.END)
                if a<d:
                    key=pre+((0,r,a),)
                    if uniform(pre,r,a,d,bisect_left(self.keys,key)):return True
                if walk(h,r,d):return True
                a=d+1
            if a<n:
                key=pre+((0,r,a),)
                if limit and key>limit:return True
                if uniform(pre,r,a,n,bisect_left(self.keys,key)):return True
            return False

        def walk(h,r,d):
            nonlocal last
            if limit and h[:-1]>limit:return True
            index=bisect_left(self.keys,h)
            g=self.graphs[index]
            has,base=mt.event(g,r)
            if d:
                for j in mt.each(has^(1<<r)):
                    if series(h[:-1],j,d):return True
            if limit and (h>limit or strict and h==limit):return True
            # 边界事件用完整矩阵。无关分支在后面也不会影响目标。
            v[:]=apply(base,v)
            if has&(1<<i):
                last=h
                if target and v[-1]>=target:return True
            return h==limit

        for r in range(i):
            if series((),r,self.maxD+1):return last,v[-1]
        if v[i]!=1:raise ArithmeticError("末事件以后目标质量不为 1")
        self.full=last,v[-1]
        if target and target>v[-1]:return wy.extend((),i,target-v[-1]-1),target
        return last,v[-1]

def unpack(y, *, check=False):
    y = tuple(y)
    if any(type(t) is not int or t <= 0 for t in y) or (y and y[0] != 1):
        raise ValueError("非空词须以 1 起首且各位均为正整数")
    profiles = []
    a, width = 0, 1
    table = []
    for j, v in enumerate(y):
        c = wy._read(profiles, v)
        if check and j:
            renew = j == 1
            if j > 1:
                old = a + 1 + (j - a - 1) % width
                bound = wy._copy(profiles, table, table[old], a, j - old)
                if c[::-1] > bound[::-1]:
                    raise ValueError("超过原生返回上界")
                renew = c != bound
            if renew and j + 1 < len(y):
                a = wy.bad_root(wy._read(profiles, v + 1))
                width = j - a
        table.append(c)
        if j + 1 < len(y):
            profiles.append(Profile(table, y[: j + 1]))
    return tuple(table), profiles


def standard(y):
    try:
        unpack(y, check=True)
    except ValueError:
        return False
    return True


@lru_cache(maxsize=1536)
def _step(y, n, check):
    table, P = unpack(y, check=check)
    if not n or not y or y[-1] == 1:
        return y[:-1]
    seam, a = wy._seam(table, P)
    x = len(y) - 1
    width = x - a
    out = list(table[:-1])
    nums = list(y[:-1])
    for i in range(x, x + n * width):
        if i == x:
            c = seam
        else:
            f = a + 1 + (i - a - 1) % width
            c = wy._copy(P, out, out[f], a, i - f)
        v = wy._save(P, c)
        nums.append(v)
        out.append(c)
        if i + 1 < x + n * width:
            P.append(Profile(out, nums))
    return tuple(nums)


def step(y, n, *, check=True):
    """用原生坏根、接缝与整块搬移，参数 n 为完整份数。"""
    if type(n) is not int or n < 0:
        raise ValueError("下标须为非负整数")
    return _step(tuple(y), n, check)


def decode(A,*,check=True):
    vals=[];P=[]
    for i,c in enumerate(A):
        u=wy._save(P,c,check)
        vals.append(u)
        if i+1<len(A):P.append(Profile(A[:i+1],vals))
    return tuple(vals)
