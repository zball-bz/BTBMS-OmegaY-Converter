"""升回早一层时的所有真实地址。低费支撑留在旧位，整表另取像。"""
from low.native_bt import _prefix, _word
if __package__:
    from .sinking_tip import *
else:
    from sinking_tip import *
from experimental.path_profile import key
if __package__:
    from .direct_path import Full,bumped
else:
    from direct_path import Full,bumped

def H(p,k):return plus((),p,k)

def ports(v,st):
    b=v.b
    A=raw.step(v.table(),2)
    z=len(A)-1
    D=v.levels[0]
    # 早纯哨、普通先头留一份。
    A=raw.cap(A,0,H(0,D),1,via=1)
    p=z
    end=p+b+1
    A=A[:end+1]
    assert H(0,D-1)==max(A[p])
    for i in range(b,-1,-1):
        s=p+i
        h=H(p,v.levels[i])
        old=A
        assert old[-1][s]==h
        front=max(old[s],default=())
        if i:assert front==H(p,v.levels[i-1])
        if i==0:
            Q=H(p,D-1)
        elif i==b:Q=max(A[p])
        else:Q=plus(h,s,v.levels[i]-1)
        assert raw.Lookup(old).floor(s,h,True)==Q
        # 各真实后续首缝，至少三份。
        A=raw.cap(old,s,h,3)
        width=end-s
        for k in range(1,4):
            q=s+k*width
            assert A[q][:s]==old[s]
            for j in range(k):
                exp=w.moved(Q,s,j*width)
                assert A[q][s+j*width]==exp
            if i:
                assert all(A[q][z]==front for z in range(p,s))
            for j in range(s+1,end):
                if old[-1][j] and old[-1][j]<h:
                    assert A[q][j]>=old[-1][j]
                    st['witness']+=1
            st['later']+=1
        st['stage']+=1
        # 只需留一枚旧轮参考与一处可启动的新缝。
        end=s+2*width
        A=A[:end+1]

class Fixed(Full):
    def __init__(self,v,n):
        self.v=v;self.n=n
        self.m=v.b;self.q=0
        self.budget=3*(self.m+2)
        self.raw=f=v.form()[:-1]
        self.orig=gr.step(v.form(),n)
        last=f[-1:]
        ext=last
        for j in range(1,n+2):ext+=bumped(last,self.m+1,j)
        self.bound=f[1:-1]+ext
        assert self.orig==((),)+self.bound[:-1]
    def make(self,T,x,st):
        kits=[]
        assert T<key(self.bound,0,())
        for i in range(self.m+1):
            for alias in self.aliases(x,i):
                a=key(self.bound[i:],i,alias)
                if T>=a:continue
                st['eligible']+=1
                if i==self.m:
                    k=0
                    while k<len(T) and T[k]==a[k]:k+=1
                    if k:st['fixed']+=1
                    assert k<len(a)
                    U=self.bound[i:i+1]
                else:
                    k=0;U=self.bound[i:]
                ext=alias+(self.mark(x),)
                V=key(U,i+1,ext)
                kits.append((k,V,i))
        return kits

def run(D=5,rounds=6,seed=741):
    st=Counter();rng=Random(seed)
    for v in series(D):
        try:
            ports(v,st)
            for n in (1,2):
                m=Fixed(v,n)
                b=gr.decode(m.orig)
                for _ in range(rounds):
                    if not b:break
                    f=gr.encode(b,check=False)
                    m.profile(f,st);st['tables']+=1
                    b=bt_step(b,rng.choice((0,0,1,1,2)))
                    l=len(tuple(_word(b)))
                    if l>800:break
                    if l>100 or l>7 and not rng.randrange(8):b=_prefix(b,rng.randrange(1,l))
            st['words']+=1
        except:print(v,flush=True);raise
    return dict(st)

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
