try:from .early_global import *
except ImportError:from early_global import *
def check(D=3,R=3,N=3,verbose=False):
    st=Counter()
    for d in range(D+1):
      H=plus((),0,d+1)
      for r in range(1,R+1):
        items=list(addresses(d,r))+[plus(H,r,0)]
        for mu in items:
         if mu==plus((),0,0):continue
         for P in ((),(d+1,)):
            v=Edge(P+(d+1,),r,mu)
            try:
              assert bt_standard(v.bt()) and w.standard(v.y())
              assert identify(True,v.bt())==identify(False,v.y())==v
              if not P and verbose:print(v.y(),v.static,show_bt(v.bt()))
              for n in range(1,N+1):
                 u=v.positive(n);b=u.bt()
                 assert identify(True,u.bt())==identify(False,u.y())==u
                 assert w.step(v.y(),n)==u.y() and bt_standard(b)
                 if v.static:assert bt_step(v.bt(),n)==b
                 else:assert bt_step(v.bt(),n)<=b<bt_step(v.bt(),n+3)
                 st['copy'if v.static else 'rise']+=1
            except:print(v,v.y(),show_bt(v.bt()));raise
    return st

if __name__=='__main__':print(check())
