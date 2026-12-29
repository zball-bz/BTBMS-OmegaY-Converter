"""Strict constant prefix followed by one increment. The last real row is cloned."""
from collections import Counter
from random import Random
from experimental.constant_path import Ribbon,canonical,valid,plus
from experimental.constant_path_checks import stream,random_path
from experimental.terminal_path import Cut,expose
from experimental.positive_triangle import Triangle,w,gr,raw
from experimental.path_profile import key
if __package__:
    from .direct_path import Full,bumped
else:
    from direct_path import Full,bumped
from low.native_bt import _prefix, _word, bt_step

def tip(v):
    return Cut(v,(plus((),0,0),)*(len(v.s)+1))

def accepted(v):
    return bool(v and not v.whole and v.levels[0]>0)

def transform(t,bt=False):
    z=Cut.read(bt,t)
    if not z or not accepted(z.old) or z!=tip(z.old):
        raise ValueError('非正直接前缀加一')
    return z.at(not bt)


def repeats(c,m,L):
    return tuple(bumped((c,),m,j)[0]for j in range(L))

class Tip(Full):
    def __init__(self,v,n):
        assert accepted(v)
        self.v=v;self.q=v.q;self.n=n
        f=self.raw=expose(v)
        m=self.m=len(f)-2
        self.budget=3*(m+2)
        self.hats={}
        self.parts={m:repeats(f[-1],m+1,n+2)}
        for i in reversed(range(m)):
            c=f[i+1:i+2]
            b=self.parts[i+1]
            z=c+b
            if v.fees[i]<v.fees[i+1]:
                p,hit=canonical(b,i)
                self.hats[i]=p if hit else ()
                z=p+bumped(z,i+1,len(p)) if hit else p
            self.parts[i]=z
        t=tip(v)
        self.orig=gr.step(t.form(),n)
        assert self.orig==((),)+self.parts[0][:-1],(t.y(),self.orig,self.parts[0])
    def make(self,T,x,st):
        kits=[];q=self.q
        assert T<key(self.parts[0],0,())
        for i in range(self.m+1):
            for alias in self.aliases(x,i):
                a=key(self.parts[i],i,alias)
                if T>=a:continue
                st['eligible']+=1
                p=self.hats.get(i,())
                pos=i+1
                if i in self.hats and (not p or T<key(p,i,alias)):
                    late=alias+(self.mark(x)-1,)
                    assert T<key(self.parts[i+1],i+1,late)
                    st['gap'if p else 'skip']+=1
                    continue
                if p:
                    assert T[:len(p)]==key(p,i,alias)
                    st['fixed']+=1
                ext=alias+(self.mark(x),)
                if i==self.m:
                    k=0
                    while k<len(T) and T[k]==a[k]:k+=1
                    assert k<len(a)
                    assert k==len(T) or T[k]<a[k]
                    if k:st['siblings']+=1
                    pre=k
                    template=(self.raw[i+1],)
                else:
                    template=(self.raw[i+1],)+self.parts[i+1]
                    pre=len(p)
                V=key(template,pos,ext)
                kits.append((pre,V,i))
        return kits

def dormant(v,n,st):
    q=v.q;m=len(v.s);t=tip(v);A=t.table()
    B=raw.step(A,n)
    assert all(B[j][:m]==A[m] and not any(B[j][m:])for j in range(m,m+n+1))
    R=raw.step(B,4);width=m+n-q
    assert w.bad_root(B[-1])==q
    for c in range(3):
        x=q+c*width
        t2=x+width
        z=m+c*width
        assert R[t2][q:x] == R[x][q:x]
        for j in range(z,t2):
            assert not R[t2][j]
        for j in range(q+1,m):
            assert R[t2][j+c*width]==w.moved(A[m][j],q,c*width)
    st['clones']+=1
    if not v.tight:return
    if not n or q==0 or not v.r:
        return
    # 纯哨在更早直接号时，末自付人到端点可以先插一次。
    a=R[:q+3*width+1];b=len(a)-1;g=m-1
    Q=v.s[-1]
    D=raw.cap(a,g,Q,1)
    zp=b+1
    assert not D[zp][b-1] or b-1<g
    Qp=w.moved(Q,g,b-g)
    assert Q<Qp and D[zp][b]==Qp and D[zp][q]==v.s[q]
    for i in range(q+1,b):
        if a[b][i] and a[b][i]<Q:
            assert D[zp][i]>=a[b][i]
    Z=raw.step(D[:zp+1],4)
    assert w.bad_root(D[zp])==q
    assert Z[zp][b]==Qp
    for i in range(q+1,b):
        if a[b][i] and a[b][i]<Q:assert Z[zp][i]>=a[b][i]
    st['launch']+=1

def one(v,st,rng,rounds=2):
    if not accepted(v):return
    try:
        t=tip(v)
        assert t.form()==Triangle(t.table()).form()
        if len(t.bt())<27:
            y,b=t.terms()
            assert transform(y)==b and transform(b,True)==y
            st['inverse']+=1
        for n in (1,3):
            dormant(v,n,st)
            z=Tip(v,n)
            b=gr.decode(z.orig)
            for _ in range(rounds):
                if not b:break
                z.profile(gr.encode(b,check=False),st)
                st['tables']+=1
                b=bt_step(b,rng.choice((0,0,1,1,2)))
                size=len(tuple(_word(b)))
                if size>750:break
                if size>140 or (size>8 and rng.randrange(7)==0):
                    b=_prefix(b,rng.randrange(1,size))
        st['input']+=1;st['tight']+=int(v.tight);st['zero']+=int(not v.levels[-1]);st['copies']+=int(v.r<v.q)
        st['old']+=int(any(h for h in z.hats.values()))
    except Exception:print('failed',v.label(),v.y(),flush=True);raise

def run(D=2,N=4,rounds=2,seed=42):
    rng=Random(seed);st=Counter()
    for v in stream(D,N):one(v,st,rng,rounds)
    return dict(st)

def stress(D=4,N=8,count=180,rounds=3,seed=48):
    rng=Random(seed);st=Counter()
    while st['input']<count:
        v=random_path(rng.randint(1,D),rng.randint(4,N),rng)
        if not accepted(v)or len(v.form())>35:continue
        one(v,st,rng,rounds)
    return dict(st)
if __name__=='__main__':
    import sys
    print(dict(run=run,stress=stress)[sys.argv[1]](*map(int,sys.argv[2:])))

def receipts(v,n,st):
    """检查末用户按 Q 移动、第 k 枚叶截尾、改为较少枚叶。"""
    m=len(v.s);b=m-1;w0=m+n-v.q
    r=raw.step(raw.step(tip(v).table(),n),6)[:v.q+5*w0+1]
    # 先移动一次根，最低真外号不再是位置零。
    offs=len(r)-1
    if not r[-1][1]:return
    s=raw.cap(r,0,v.s[0],1,via=1)
    q=v.q+offs;g=b+offs
    end=q+3*w0
    s=s[:end+1]
    mu=s[end][g];H=s[g][q]
    assert mu==w.moved(v.s[b],0,offs)
    assert mu>w.extend((),0,0)
    # 插入一枚真实较低的支撑，检查 g 移动后这枚活跃肯定仍在。
    r0=q+w0
    small=w.extend((),offs,0)
    if raw.Lookup(s).available(r0,small) and s[end][r0]>=small:
        s=raw.cap(s,r0,small,1)[:end+1]
        assert s[end][g]==mu and ()<s[end][r0]<mu
        st['witness']+=1
    d=raw.cap(s,g,mu,1)
    for count in range(1,n+1):
        z=end+count
        assert d[z][q]==H and w.bad_root(d[z])==q
        assert d[z][end]==w.moved(mu,g,end-g)>=mu
        assert all(not h for h in d[z][end+1:])
        A=raw.step(d[:z+1],3)
        assert A[z][end]==d[z][end]
        for i in range(g,end):
            if 0<len(s[end][i]) and s[end][i]<mu:
                assert d[z][i]>=s[end][i] and A[z][i]>=s[end][i]
                st['active']+=1
        for i in range(q+1,g):
            assert A[z][i]==s[g][i]
        for i in range(end+1,z):
            assert not A[z][i] and A[i][:end+1]==d[z][:end+1]
        st['cut']+=1
    st['opened']+=1;st['highest']+=int(v.tight)


def openings(D=2,N=4):
    st=Counter()
    for v in stream(D,N):
        if not accepted(v):continue
        try:receipts(v,4,st)
        except Exception:print(v.label(),flush=True);raise
    return dict(st)
