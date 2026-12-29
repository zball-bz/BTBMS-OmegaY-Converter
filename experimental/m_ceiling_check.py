"""m_ceiling 原始词候选的实际列检查，覆盖 H 搬移、两次访问和良序门。"""
from collections import Counter
from dataclasses import dataclass
from full import weak_y as wy
from full.normal_y import normalize
from experimental.ledge_v_port import _run, _lower

def one(p,k=0):return wy.extend((),p,k)

def fee(p,q,k,d):return wy.extend(one(p,d+1),q,k)


def candidate(d):
    a=d+3;h=1+(a-1)*a*(a+4)//6
    m=d+5;n=m+h
    u=n+h-2*d;s=2*u-n-2
    Y=(1,2,m,n,u,s,s+1)
    return Y,(1,a,h,h+1)+Y[1:]


def motion(y,c,z,h,u,score):
    a=len(y)-1
    assert c<=u<a
    old,profiles=wy._unpack(y,False)
    if z<a:assert old[a][z]
    v=_lower(y,c,z,h)
    step=_run(v,1)
    width=a-c
    def f(j):return j+(width if j>=c else 0)
    out=step[:f(u)+1]
    table=wy._unpack(out,False)[0]
    assert table[:a]==old[:a]
    for j in range(u+1):
        for i in range(j):
            assert table[f(j)][f(i)]==wy.moved(old[j][i],c,width)
            score["exact"]+=1
    for i in range(z):
        cap=profiles[i].floor(h,strict=True)
        assert min(table[f(c)][i],cap)==min(old[z][i],cap)
        score["strict"]+=1
    score["moves"]+=1
    score["max"]=max(score["max"],len(out))
    return out,table,f

@dataclass
class State:
    d:int
    y:tuple
    p:int
    q:int
    g:int
    t:int
    rest:tuple
    score:Counter

    def update(self,c,z,h):
        u=self.rest[-1]
        self.y,table,f=motion(self.y,c,z,h,u,self.score)
        self.p,self.q,self.g,self.t=map(f,(self.p,self.q,self.g,self.t))
        self.rest=tuple(map(f,self.rest[:-1]))
        self.check(table)
        return table

    def check(self,a):
        p,q,g,t,d=self.p,self.q,self.g,self.t,self.d
        high=one(p,d+1)
        assert a[q][p]==a[g][p]==a[g][q]==high
        assert a[t][p]==one(p,d)and a[t][q]==fee(p,q,1,d)
        assert a[t][g]==one(0)
        for x in self.rest+(len(self.y)-1,):
            assert a[x][p]==one(p,d)
            assert a[x][q]>=fee(p,q,0,d)
            assert a[x][g]and a[x][t]
            self.score["reserve"]+=1

    def restore(self):
        self.update(self.t,len(self.y)-1,one(0))

    def insert(self):
        self.restore()
        z=self.q
        a=self.update(self.q,self.g,one(self.p,self.d+1))
        assert all(a[x][z]>=fee(self.p,z,self.d,self.d)for x in self.rest+(len(a)-1,))
        return z

    def verify(self):
        p,q,g,t,d=self.p,self.q,self.g,self.t,self.d
        u=self.rest[-1]
        a=self.update(p,q,one(p,d+1))
        assert all(a[x][p]>=one(p,d)for x in self.rest+(len(a)-1,))
        p=self.p
        z0=self.insert()
        q,g,t=self.q,self.g,self.t
        n=len(self.y)-1
        y,arr,_=motion(self.y,q,n,fee(p,q,0,d),q,self.score)
        assert arr[-1][p]==one(p,d+1)
        assert arr[-1][z0]>=fee(p,z0,d,d)
        y,arr,f=motion(y,p,len(y)-1,one(p,d+1),self.rest[-1],self.score)
        assert arr[f(p)][z0]>=fee(p,z0,d,d)
        y,arr,f=motion(self.y,z0,n,fee(p,z0,d,d),self.rest[-1],self.score)
        assert arr[f(z0)][g] and arr[f(z0)][t]
        old_wit=self.rest[-1]
        self.restore()
        assert old_wit<self.t and q==self.q and g==self.g
        arr=self.update(self.q,self.t,fee(p,self.q,1,d))
        assert arr[old_wit][g] and arr[self.q][g]
        assert arr[self.q][q]>=fee(p,q,0,d)
        for z in self.rest+(len(arr)-1,):
            assert arr[z][q]>=fee(p,q,0,d) and arr[z][g]
        x=self.insert()
        assert g<x<self.q
        arr=wy._unpack(self.y,False)[0]
        for z in self.rest+(len(arr)-1,):
            assert arr[z][q]>=fee(p,q,0,d) and arr[z][g]
            assert arr[z][x]>=fee(p,x,d,d)
        self.score["cases"]+=1


def test(dmax=4,n=10):
    c=Counter()
    for d in range(1,dmax+1):
        y,ys=candidate(d)
        assert normalize(y)==ys
        orig=_run(y,n)
        assert orig==y[:-2]+(y[-2],)*(n+1)
        v=State(d,orig,1,2,3,4,tuple(range(5,len(orig)-1)),c)
        v.check(wy._unpack(orig,False)[0])
        v.verify()
    print(dict(c))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
