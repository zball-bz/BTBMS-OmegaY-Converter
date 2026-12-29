"""直付用户在第二根复位，两处同样的周期段，中间保留一笔 C。"""
try:
    from .direct_pivot import *
    from .direct_shadow_mix import stem,write,read
except ImportError:
    from direct_pivot import *
    from direct_shadow_mix import stem,write,read
from experimental import m_open as o

@dataclass(frozen=True)
class Gate(Pivot):
    @property
    def trigger(self):
        k=w.degree(self.theta)
        return self.H if k+1==self.D else plus(self.H,1,k+1)
    def table(self):
        b=self.pre
        g=tuple(w.moved(self.mu,2,i)for i in range(self.a))
        t=b[:2]+tuple(b[2]+g[:i]for i in range(self.a))
        return fp.at_y(t+((raw.Lookup(b).floor(0,self.trigger),self.trigger)+g,),self.prefix)
    def unit(self,z):
        b=(self.G(z),)
        for i in range(1,self.m+1):
            g=discount(self.Z,z,z)if i==self.m else L(self.D)+K(self.d,z)+opt(self.d)
            b+=(bill(discount(self.W,z,z),z+i,z+i+1)+bill(g+L(0),z,z+i+1),)
        return b
    @property
    def z(self):return self.width+1
    def form(self):
        return fp.at_bt(((),)+self.unit(0)+(((0,self.C),),)+self.unit(self.z),self.prefix)

def gate(v):return Gate(v.D,v.t,v.mu,v.theta,v.a,v.prefix)

def start_gate(v,n,cert=False):
    a=v.branch(n)
    needs=int(v.selfpaid and v.a>1)
    pp=len(v.prefix)
    r=n+needs*(n+1)
    f=v.btstep(r+int(bool(pp)))
    gap=len(f)-(v.width if pp else 0);base=0
    if pp:
        f=write(f[:gap+1],0,tuple((k,())for k in v.prefix),pp,cert)
        base=gap*pp
    pos=tuple(i*gap for i in range(pp+1))+tuple(range(base+v.z,base+gap))
    marks={}
    if v.selfpaid:
        for j in range(n+1):
            q=pp+1+j*(v.a+1)
            g=q+1
            fee=w.moved(w.moved(stem(v.mu),0,pp),pp+1,j*(v.a+1))
            for i in range(v.a):marks[g+i]=(fee,q,(w.degree(v.mu),)*v.a)
            if needs:
                g0=pos[g];cut=pos[-2]
                W=tuple((k,())for k in v.prefix)+read(v.W[:-1],{0:pos[pp],1:pos[q]})
                delta=cut-g0
                f=write(f[:cut+1],g0,W,v.a-1,cert)
                pos=pos[:g+1]+tuple(g0+k*delta for k in range(1,v.a))+tuple(x+delta*(v.a-1)for x in pos[g+1:-2])
    return Seam(v,a,f[:pos[-1]+1],pos,marks,v)

def recognize_gate(bt,term):
    u=tuple(term)
    if bt:
        f=gr.encode(u)
        n=len(f)//2
        v=gate(recognize(True,gr.decode(f[:n])))
    else:
        c=w.encode(u)
        i=w.bad_root(c[-1]);k=len(c)
        b=c[-1][:i-1]+(c[-2][i-1],raw.Lookup(c).floor(i,c[-1][i],True))+c[-1][i+1:]
        v=gate(recognize(False,w.decode(c[:-1]+(b,))))
    if v.at(bt)!=u:raise ValueError('不在第二根复位档')
    return v

def to_y(b):return recognize_gate(True,b).y()
def to_bt(y):return recognize_gate(False,y).bt()

def dual_gate(N=750,seed=311):
    rng=Random(seed)
    for _ in range(N):
        v=gate(sample(rng))
        try:assert v==recognize_gate(True,v.bt())==recognize_gate(False,v.y())
        except:print(v,v.y(),show_bt(v.bt()));raise
    return N

def test_gate(D=3,M=3):
    st=Counter();pairs={}
    for u in variants(D,M):
        v=gate(u)
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            pairs[v.y()]=v.bt();pairs[u.y()]=u.bt();st['terms']+=1
            start_gate(v,2).check(st)
        except:print(v,v.y(),show_bt(v.bt()));raise
    k=sorted(pairs)
    for y,z in zip(k,k[1:]):
        if pairs[y]>=pairs[z]:raise AssertionError((y,z,show_bt(pairs[y]),show_bt(pairs[z])))
    return st

def moves_gate(N=110,seed=166):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        v=gate(sample(rng));path=[]
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            for n in range(3):
                z=start_gate(v,n,not n).check(st)
                for k in range(3):
                    x=z;path=[]
                    for j in range(26):
                        if not x.a:break
                        m=0 if len(x.a)>22 or len(x.f)>160 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st,k==0 and j==0);st['steps']+=1
                        if x.a:x.check(st)
            st['rows']+=1
        except:print(v,n,path,v.y(),show_bt(v.bt()));raise
    return st
if __name__=='__main__':print(test_gate(),flush=True);print(dual_gate(),flush=True);print(moves_gate())
