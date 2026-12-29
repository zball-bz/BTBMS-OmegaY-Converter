"""直接在 ω-Y 地址表做实际取支，无须形成数值或枚举可用地址。输入须为原始有序表。"""
from __future__ import annotations
from full import weak_y as w


class Lookup:
    def __init__(self,table):
        self.a=table
        self.cache={}

    def available(self,i,h):
        """按末对测试，不递归遍历其它较早位置。空地址是底。"""
        if not h:return True
        for k in reversed(range(len(h)-1)):
            r=h[k][1]
            if i<r:return False
            if i>r and self.a[i][r]<h[:k+1]+(w.END,):return False
            i=r
        return True

    def floor(self,i,h,strict=False):
        """h 的首号 ≤i 时返回不超过（strict 时严格小于）它的最大地址。
        对更高的 h 只作截盖，用 h 自己代表不截断。"""
        if not h or h[0][1]>i:return h
        if not strict and self.available(i,h):return h
        key=i,h,strict
        if key in self.cache:return self.cache[key]
        value=self._floor(i,h,strict)
        self.cache[key]=value
        return value

    def _floor(self,i,h,strict):
        row=self.a[i]
        p=h[0][1]
        if p==i:
            d=h[0][2]-1
            if d>=0:return w.extend((),i,d)
            return max(row,default=())
        r=w.root(h)
        if r<i and self.available(i,h):
            d=w.degree(h)
            if d:return w.extend(h,i,d-1)
        # 继承部分。k 在该列上截到 s，s 高于阈值时向 k 自己询问。
        best=()
        for k,s in enumerate(row):
            if s<=best:continue
            if s<h or (s==h and not strict):best=s
            else:best=max(best,self.floor(k,h,strict))
        # 只有某个真前缀加 (i,d) 才可能落在前缀之下但超过继承部分。
        for k in range(1,len(h)-1):
            t=h[k][1]
            if t<i:continue
            if h[k-1][1]>=i:break
            prefix=h[:k]+(w.END,)
            if self.available(i,prefix):
                d=h[k-1][2]-1 if t>i else h[k][2]-1
                if d>=0:best=max(best,w.extend(prefix,i,d))
            break
        return best


def copy(a,L,old,c,delta):
    z=c+delta
    b=w.moved(old[c],c,delta)
    mid=tuple(min(a[z][i],L.floor(i,b))for i in range(c,z))
    return old[:c]+mid+tuple(w.moved(h,c,delta)for h in old[c:])


def step(table,n):
    if type(n)is not int or n<0:raise ValueError("要求自然数支号")
    if not table:return ()
    c=w.bad_root(table[-1])
    if c<0 or not n:return tuple(table[:-1])
    x=len(table)-1
    delta=x-c
    a=list(table[:-1])
    L=Lookup(a)
    top=table[-1][c]
    seam=table[c]+(L.floor(c,top,True),)+table[-1][c+1:]
    a.append(seam)
    for i in range(x+1,x+n*delta):
        f=c+1+(i-c-1)%delta
        a.append(copy(a,L,a[f],c,i-f))
    return tuple(a)

def cap(table,c,h,n,via=None):
    x=len(table)-1
    if via is None:via=x
    a=tuple(table)
    L=Lookup(a)
    if not(0<=c<via<=x and a[via][c]>=h and L.available(c,h)and(via==x or a[x][via])):
        raise ValueError("该支付或参考点不可用")
    v=tuple(min(t,L.floor(i,h,strict=i>c))for i,t in enumerate(a[via]))+((),)*(x-via)
    if w.bad_root(v)!=c:raise ValueError("截低未落在预定支付点")
    return step(a[:-1]+(v,),n)

def insert(table,right,c,h,via=None):
    """按给定参考点取一次，保留最后一枚内部右哨的像。"""
    delta=len(table)-1-c
    def move(p):return p if p<c else p+delta
    active=tuple(move(p)for p in right[:-1])
    a=cap(table,c,h,1,via)
    return a[:active[-1]+1],active,move
