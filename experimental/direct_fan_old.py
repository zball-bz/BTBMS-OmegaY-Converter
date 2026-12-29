"""用户下降经过第一直接号的旧低格。"""
from low.native_bt import _word,_prefix
try:from .direct_fan import *
except ImportError:from direct_fan import *

def terms(r):
    if r.r!=r.q or r.r<1 or not r.levels[-2]:raise ValueError('需要最后两个连续直接号')
    p=r.q-1
    for i in range(r.q+1,len(r.s)):
        h=r.s[i]
        if h>=r.s[p]or h[0][1]!=p or w.root(h)>=i:raise ValueError('必须从倒数第二直接根降次，且不取本号')
    k=next((i-r.q for i in range(r.q+1,len(r.s))if r.s[i][0]!=r.s[p][0]),None)
    if not k:raise ValueError('必须有降到早次')
    return k,r.fees[r.q:]

def old_word(r):
    k,fees=terms(r)
    V=[()]
    p=r.q-1
    for j,h in enumerate(fees):
        v=bill(tuple((d,(a-p-1 if a>p else 0 if a>=0 else -1))for d,a in h),j,j+1)
        if j==k:
            V+=[v[:p+1]]
            break
        if j:
            t=gr.rest(V[-1],j,v,j+1)
            v+=gr._move((t,),lambda a:a+int(a>=j))[0]
        V.append(v)
    b=len(V)
    V.append(bill(tuple((i,-1)for i in r.levels[:-1]),0,b))
    for j,h in enumerate(fees):
        x=b+j
        v=bill(tuple((d,(a-r.q+b if a>p else 0 if a>=0 else -1))for d,a in h),x,x+1)
        if j:
            t=gr.rest(V[-1],x,v,x+1)
            v+=gr._move((t,),lambda a:a+int(a>=x))[0]
        V.append(v)
    return tuple(V)

def oldsample(rng,D=4,m=6):
    d=rng.randint(1,D);t=rng.randint(0,d)
    u=plus((),0,d)
    s=[u,plus((),1,t)]
    def go(h,r,j,can):
        for x in range(r,len(s)):
            if s[x]>=h:
                for k in range(j):
                    z=plus(h,x,k)
                    if z<=s[-1]:can.append(z)
                    go(z,x+1,k,can)
    for _ in range(rng.randrange(m)):
        cans=[];go(u,1,d,cans);s.append(rng.choice(cans))
    for _ in range(rng.randint(1,m)):
        cans=[]
        for i in range(d):
            h=plus((),0,i)
            if h<=s[-1]:cans.append(h)
            go(h,1,i,cans)
        s.append(rng.choice(cans))
    P=tuple(sorted((rng.randint(d,d+1)for _ in range(rng.randrange(3))),reverse=True))
    return Ribbon(tuple(plus((),i,h)for i,h in enumerate(P))+tuple(w.moved(h,0,len(P))for h in s))

def examine(r,n,f,st):
 k,W=terms(r)
 lead=tuple((j,())for j in r.levels[:-2])
 D=r.levels[-2]
 C=lead+((D,()),)
 m=len(W)-1;s=k+2
 top=gr.step(r.form(),n)[1:]
 def whole(z):return gr._move(top,lambda i:i+z)
 def model(z,b):return gr._move(top[s:],lambda i:i-s+z if i>=s else b)
 def price(h,xs,old):return tuple((d,())if i<0 else o.named(old if i==r.q-1 else xs[i-r.q],d)for d,i in h)
 def leaf(z,b):
    v=whole(z)[:s-1]
    return v[:-1]+(v[-1][:-1]+bill(K(D-1,b),z+k,z+k+1),)
 def scan(f,history):
    nodes=list(history)
    for i,c0 in enumerate(f):
        x=len(nodes)
        end=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
        T=f[i+1:end]
        assert T<=whole(x),(T,whole(x))
        A=T>=leaf(x,x)
        if A:assert T[:s-1]==leaf(x,x)
        b=None;count=None
        if not A and len(T)>=s-1:
            c=T[s-2]
            if len(c)>len(lead):
                h=c[len(lead)][1]
                if h[0]==D-1 and h[1]and len(h[1][0])>=2:
                    p=h[1][0][1][0]
                    if p<x and T>=leaf(x,p)and T<=model(x,p):
                        b=p
                        style=model(x,p);count=0
                        while count<n and len(T)>=(m+1)*(count+1) and T[:(m+1)*(count+1)]==style[:(m+1)*(count+1)]:count+=1
                        st['old']+=1
        actors=[];total=();new=[]
        for j,(z,h)in enumerate(c0):
            total=o.add(total,gr.key(h,x))
            cap=price(W[0],(z,),0)
            assert total<=cap
            if total==cap:
                assert j+1==len(c0)
                actors.append((z,x))
            N=nodes[z]
            if N[0]and N[1]<C and total>=C:
                if total==C and j+1==len(c0):
                    assert T<=model(x,z)
                    st['handoff']+=1
                else:
                    assert z<x<z+s and c0==whole(z)[x-z-1] and T==whole(z)[x-z:s-1],(z,x,c0,T,whole(z))
            for chain in N[4]:
                y=chain[0]
                p0=nodes[y][2]
                if p0 is None:continue
                d=len(chain)-1
                cap=price(W[d],chain,p0)
                assert total<=cap,(x,z,d,cap,total)
                if total==cap:
                    tpl=model(y,p0)[d]
                    mp=lambda i:chain[i-y] if y<=i<y+d+1 else x+i-y-d-1 if i>y+d else i
                    target=gr._move((tpl[len(W[d]):],),mp)[0]
                    assert c0[j+1:]<=target,(x,z,d,c0[j+1:],target)
                    if c0[j+1:]==target:
                        if d<m:actors.append(chain+(x,))
                        else:
                            assert b is None or b<p0 or b==p0 and count<nodes[y][3]
                            assert T<model(x,p0)[:(m+1)*nodes[y][3]]
                            st['renew']+=1
                    st['hits']+=1
            st['slots']+=1
        nodes.append((A,total,b,count,actors))
        for _,(_,h0)in c0:
            if h0:scan(h0,nodes)
 scan(f,[])

def run(N=100,seed=28):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        z=oldsample(rng,m=4)
        try:
            assert z.form()==old_word(z)
            y,b=z.terms()
            assert Ribbon.from_bt(b)==z
            for n in range(1,3):
                b=bt_step(z.bt(),n);path=[]
                for i in range(26):
                    if not b:break
                    examine(z,n,gr.encode(b,check=False),st)
                    step=rng.choice((0,0,1,1,2,3));path.append(step)
                    b=bt_step(b,step);st['tables']+=1
                    l=len(tuple(_word(b)))
                    if l>850:break
                    if l>200 or l>25 and rng.randrange(11)==0:
                        m=rng.randrange(1,l);path.append(-m);b=_prefix(b,m)
            st['rows']+=1
        except:
            print(z.label(),z.y(),show_bt(z.bt())[:700],flush=True)
            if 'path'in locals():print(n,path,show_bt(b)[:700],flush=True)
            raise
    return st
if __name__=='__main__':print(run())

def read_old(t,bt=False):
    z=Ribbon.from_bt(t)if bt else Ribbon.from_y(t)
    if z is None:raise ValueError('非公用地址表达')
    terms(z)
    if z.at(bt)!=tuple(t):raise ValueError('并非规定的实词')
    return z
def to_bt(t):return read_old(t).bt()
def to_y(t):return read_old(t,True).y()
