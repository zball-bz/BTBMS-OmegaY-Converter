"""在已复制的一整组前缀上核对两个方向和真实取支。"""
from full.lower_row import Bundle,Batch,w
from experimental.bundle_cover import sample
from full.embedding import bt_standard
from low.native_bt import bt_step
from random import Random
from collections import Counter
from convert import _derive

def test(a,N=65):
 st=Counter();gen=Random(128)
 for v in sample(a,5,N,gen):
    for u in (v,Bundle(a,(v.items[0],))):
        for l in (0,a,3):
            z=Batch(u.a,u.items,gen.randint(2,5),l)
            assert bt_standard(z.bt())and w.standard(z.y()),z
            assert Batch.read(True,z.bt())==Batch.read(False,z.y())==z,(z,Batch.read(True,z.bt()),Batch.read(False,z.y()))
            if not l:
                assert z.y()==w.step(z.after.y(),z.copies-1) and z.bt()==bt_step(z.after.bt(),z.copies-1)
            b,k=_derive(False,z.y())
            assert b==z.bt() and _derive(True,b)[0]==z.y(),(z,b,k)
            st['agree']+=1
 print(a,st)
if __name__=='__main__':
 from sys import argv
 test(*map(int,argv[1:]))
