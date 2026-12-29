"""真实 BT 后裔上逐槽核对不同次数的余表上界。"""
from __future__ import annotations
from functools import lru_cache
from collections import Counter
from random import Random
from experimental.spine_cover import plus,word,gr,o,parts,samples
from experimental.spine import B,G
from low.native_bt import bt_step,_word,_prefix
from full.embedding import bt_standard

def plan_of(s,n):
    chain=parts(s,n)
    if chain[-1].plus:
        end=chain[-1]
        chain=chain[:-1]+(type(end)(end.head,end.d,end.blocks[:-1],True),)
    return chain

def V(d,p,j):
    return (o.named(p,d),)+word((j,)*bool(j))

def unkey(u,x,h):
    return tuple((u,o.unkey(x,a))for a in h)

def enter(A,p,s):
    # 以本组的实际主名为基准。早层结束后与纯前段归约。
    return plus(A,word(s.head))

def tagged(C,fees,x):
    u=fees[0][0]
    a=gr.key(fees[0][1],x)
    return unkey(u,x,plus(C,(a,))[:-1])+fees

class Menus:
    def __init__(self,s,n):
        self.plan=plan_of(s,n)
        self.n=n
        self.s=s
        self.menu=lru_cache(maxsize=2048)(self._menu)
        self.cap=lru_cache(maxsize=4096)(self._cap)

    def _menu(self,A,i,p):
        s=self.plan[i]
        z=enter(A,p,s)
        if s.d<0:
            return ((),)+tuple(tuple(unkey(x,x+1,z)for x in range(p,p+t))for t in range(1,self.n+1))
        first=tagged(z,G(s.d,p),p+1)
        lst=[(first,)if s.plus and not s.blocks[-1].high(s.d)else ()]
        for j in range(1,len(s.blocks)+1):
            f=[]
            for q in s.blocks[-j:]:
                last=p+len(f)
                for c in q.fees(s.d,last):f.append(tagged(z,c,p+len(f)+1))
            if s.plus:
                if lst[0]:
                    t=p+len(f)
                    f.append(tagged(z,G(s.d,t),t+1))
            else:f.extend(self.menu(s.cost(A,last),i+1,p+len(f))[-1])
            lst.append(tuple(f))
        assert all(a<b for a,b in zip(lst,lst[1:]))
        return tuple(lst)
    def _cap(self,p,t):
        # 在全部实际早号中找最小者。检查模板时不假设这些号必作父。
        result=[]
        A=()
        least=0
        for i,s in enumerate(self.plan):
            menu=self.menu(A,i,p)
            assert t<=menu[-1],(self.s.label(),i,p,t,menu[-1])
            k=next(k for k,v in enumerate(menu)if t<=v)
            if s.d<0 or s.plus:
                result.append((A,k))
                break
            head=(tagged(enter(A,p,s),G(s.d,p),p+1),)
            if t>=head:
                result.append((A,k))
                break
            result.append((A,0))
            if not t:break
            if least>=p:break
            def valid(r):return t<=self.menu(s.cost(A,r),i+1,p)[-1]
            if not valid(p-1):break
            lo,hi=least-1,p-1
            while hi>lo+1:
                m=(lo+hi)//2
                if valid(m):hi=m
                else:lo=m
            A=s.cost(A,hi)
            least=hi+1
        return tuple(result)

    def scan(self,f,stats,stack=()):
        start=len(stack)
        stack=list(stack)
        for k,c in enumerate(f):
            x=start+k
            j=k+1
            while j<len(f)and f[j]and f[j][0][0]>=x:j+=1
            t=f[k+1:j]
            cap=self.cap(x,t)
            stats['positions']+=1
            stack.append([cap,[],gr.strength(c,x)])
            z=()
            def win(p,u,A,i):
                if u>1:
                    assert t<=self.menu(A,i,x)[u-1]
                elif self.plan[i].plus:
                    assert t<=self.menu(A,i,x)[0]
                else:
                    B1=self.plan[i].cost(A,p)
                    assert t<=self.menu(B1,i+1,x)[-1],(i,x,p,u,t,B1,self.s.label())
                    stats['changes']+=1
                stats['drop']+=1
            for a,(p,h) in enumerate(c):
                z=o.add(z,gr.key(h,x))
                stats['fees']+=1
                for i,(A,count)in enumerate(stack[p][0]):
                    s=self.plan[i]
                    R=enter(A,p,s)
                    if s.d<0:
                        assert z<=R
                        if z==R:
                            assert a+1==len(c) and count>0
                            assert t<=self.menu(A,i,x)[count-1]
                            stats['tail']+=1
                        continue
                    d=s.d
                    U=plus(R,V(d,p,d))
                    if not count:
                        C=U+(B,)
                        if s.plus and not s.blocks[-1].high(d):
                            assert z<=C
                            if z==C:
                                assert a+1==len(c)and not t
                        else:assert z<C or s.plus and not t and z==(B,)
                        if s.plus and s.blocks[-1].high(d):assert z==(B,)
                    for u in range(max(1,count),len(s.blocks)+1):
                        q=s.blocks[-u]
                        high=q.high(d)
                        C=U+(word(q.tail)if high else (B,))
                        assert z<=C
                        if z==C:
                            assert a+1==len(c)
                            if high:win(p,u,A,i)
                            else:stack[-1][1].append((p,u,A,i))
                for b,u,A,i in stack[p][1]:
                    s=self.plan[i]
                    d=s.d
                    R=enter(A,b,s)
                    q=s.blocks[-u]
                    E=plus(R,V(d,b,q.h)+word(q.tail))
                    assert z<=E
                    if z==E:
                        # 中途回到外层母点，检查其余槽的父。
                        if stack[b][2]<plus(R,V(d,b,0)):
                            rest=c[a+1:]
                            assert all(parent==b for parent,_ in rest)
                            M=max(E,plus(R,V(d,b,q.r)))
                            D=z
                            for parent,z2 in rest:D=o.add(D,gr.key(z2,x))
                            assert D<=M
                            if D==M:win(b,u,A,i)
                            stats['returns']+=1
                        else:stats['excluded']+=1
                if h[1]:self.scan(h[1],stats,stack)
def run(d=3,N=16,seed=512):
    rng=Random(seed)
    stats=Counter()
    for s in samples(d,N,seed):
        assert bt_standard(s.bt())
        for n in (1,2,3):
            m=Menus(s,n)
            try:
                f=gr.step(s.form(),n)
                assert f==((),)+m.menu((),0,0)[-1]
                t=gr.decode(f)
                for _ in range(37):
                    if not t:break
                    f=gr.encode(t,check=False)
                    m.scan(f,stats)
                    stats['tables']+=1
                    t=bt_step(t,rng.choice((0,0,1,1,2,3)))
                    w=len(tuple(_word(t)))
                    if w>640:break
                    if w>105 or w>4 and rng.random()<.08:t=_prefix(t,rng.randint(1,w-1))
            except Exception:
                print('FAIL',s.label(),n,o.disp(f)[:750],stats,flush=True)
                raise
    print(d,stats)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))
