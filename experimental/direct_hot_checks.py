try:
 from .direct_hot import *
 from .early_global_checks import inspect
except ImportError:
 from direct_hot import *
 from early_global_checks import inspect
from low.native_bt import _prefix,_word


def run(D=3,T=3,trials=4,seed=754):
    st=Counter();rng=Random(seed)
    for v in allrows(D,T,True):
        for n in range(4):
            root=gr.decode(v.btstep(n))
            for t in range(trials):
                path=[];b=root
                for j in range(27):
                    if not b:break
                    try:inspect(gr.encode(b,check=False),v,n,st)
                    except:
                        print(v,n,path,show_bt(b)[:450],flush=True);raise
                    st['tables']+=1
                    k=rng.choice((0,0,1,1,2,3));path.append(k)
                    b=bt_step(b,k)
                    le=len(tuple(_word(b)))
                    if le>600:break
                    if le>140 or le>20 and rng.randrange(14)==0:
                        l=rng.randrange(1,le);path.append(-l);b=_prefix(b,l)
        st['rows']+=1
    return st


if __name__=='__main__':print(run())
