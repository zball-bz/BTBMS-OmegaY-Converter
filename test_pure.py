"""整纯列、同父槽、直接树、材料代入的程序回归。"""
import unittest
from itertools import product
from random import Random

from full import calibrated as ca, weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, show_bt, parse_bt
from low.bridge import show_y
from experimental import direct_bounds as db, direct_checks, direct_words as dt
from experimental import m_payload as pl, pure_cover as gc, shared_tail as st, low_fork
from experimental.m_multi import Branch
from experimental.pure_rows import Pure
from convert import compute,pair
from test_high import explicit


class PureTests(unittest.TestCase):
    def aligned(self,y,b,*,both=True):
        self.assertTrue(bt_standard(b))
        self.assertTrue(w.standard(y))
        self.assertEqual(ca.compare(y,b),0,(y,show_bt(b)))
        self.assertEqual(pair("y",y,roundtrip=True)[1],b)
        self.assertEqual(pair("bt",b,roundtrip=True)[0],y)
        if both:
            self.assertEqual(compute('locate-bt',show_bt(b))['result'],show_y(y))
            self.assertEqual(explicit(compute('locate-y',show_y(y),compact=True)['result']),show_bt(b))

    def test_pure_rows(self):
        for P,r in product(((1,),(2,),(2,1),(3,2),(2,2,2)),(1,2,4)):
            p=Pure(P,r)
            self.aligned(p.y(),p.bt())
            for n in (0,1,3):
                b=Branch(P,r,n)
                t=compute('whole',show_y(P)+'@'+str(r)+'/'+str(n),compact=True)
                self.assertEqual(explicit(t['bt']),show_bt(b.bt()))
                self.assertEqual(t['y'],show_y(b.y()))
                self.assertEqual(p.y_run(n),w.step(p.y(),n))
                self.assertEqual(p.bt_run(n),bt_step(p.bt(),n))
                self.aligned(b.y(),b.bt())
                offset=int(P==(1,))
                self.assertTrue(p.bt_run(n+offset)<b.bt()<p.bt_run(n+offset+1))
                for k in (1,2):
                    self.aligned(w.step(b.y(),k),b.run(k+1),both=False)

    def test_frames(self):
        for v,r,N in [((1,),1,0),((2,),1,1),((1,),3,1),((2,1),2,2),((3,2),1,1)]:
            h=pl.Frame(v,r,N)
            self.aligned(h.high(False),h.high(True))
            for samples in [((),),((1,2),),((1,3),(1,2),(1,),()),((1,3,6),(1,3,6)),((1,3,8),())]:
                if samples[0]>=h.high(False):continue
                b=tuple(pair("y",a)[1]for a in samples)
                y=h.build(False,samples,check=True)
                t=h.build(True,b,check=True)
                self.aligned(y,t)
                self.assertEqual(h.read(False,y),samples)
                self.assertEqual(h.read(True,t),b)
            for n in range(3):
                self.aligned(w.step(h.high(False),n),h.build(True,(self._high_step(h,n),)),both=False)

    def _high_step(self,h,n):
        b=((),)
        for _ in range(n):b=h.build(True,(b,))
        return b

    def test_tail(self):
        for d in (0,1,3):
            for seq in ((),(d,), (d,0,0)):
                for m in (((),),((1,2),(1,),())):
                    b=tuple(pair("y",x)[1]for x in m)
                    y=st.build(False,d,m,seq)
                    t=st.build(True,d,b,seq)
                    self.aligned(y,t)

    def test_low_fork(self):
        self.aligned((1,3,6),parse_bt("(0)(1^(2,1),1)(2^(3,1),2)"))
        self.assertEqual(ca.compare((1,3,5),low_fork.actual(6)),-1)
        self.aligned((1,3,5),low_fork.actual(5))
        self.assertEqual(ca.compare((1,3,5),low_fork.actual(5)+((),)),-1)
        self.assertGreater(low_fork.test(1)["full"],0)

    def test_direct(self):
        seen=0
        for y in direct_checks.probes(Random(157),110,3):
            item=dt.read(y)
            if not item:continue
            self.aligned(y,item.bt(),both=False)
            e=db._edges(item)
            if e and e[-1][0]and not e[-1][1]:
                z=db._limit(item)
                self.aligned(z.y,z.b,both=False)
                seen+=1
        self.assertGreater(seen,0)

    def test_cover(self):
        row=gc.cover(0,1,2)
        for n in (1,2,1):row,_=row.move(n,check=True)
        for d,r,N,P in [(0,1,1,(2,)),(1,2,1,(2,)),(2,3,1,(3,))]:
            row=gc.cover(d,N,r,P)
            for n in (0,2,1,0):
                row,_=row.move(n,check=True)


class MoreCoordinates(unittest.TestCase):
    aligned=PureTests.aligned

    def test_stacked_q(self):
        from experimental import stack_fee as sf, stack_fee_cover as cover
        from full.normal_y import normalize
        for d in range(5):
            for k in range(d+1):
                a=sf.StackFee(d,k)
                self.aligned(a.y(),a.bt())
                self.assertEqual(normalize(a.raw()),a.y())
                for j in (0,1,2):self.assertEqual(a.run(j),bt_step(a.bt(),j))
                self.assertEqual(explicit(compute("stack-fee",f"{d},{k}",compact=True)['bt']),show_bt(a.bt()))
                c=cover.make(d,k,1)
                for n in (0,2,1):c,_=c.move(n,check=True)

    def test_powers(self):
        from full import diagonal_power as dp,interior
        from experimental import direct_interior as di
        for v in ((1,),(2,1),(2,0),(3,1,0),(4,2,2,1)):
            self.aligned(dp.high(False,v),dp.high(True,v))
            for word in ((1,),(1,1),(1,2),(1,2,1),(1,3),(1,3,4)):
                t=pair("y",word)[1]
                if word>=dp.high(False,v):continue
                self.aligned(dp.build(False,v,word),dp.build(True,v,t),both=False)
        high=parse_bt('(0)(1^(2,2)(2))(1^(3,3))(3^(4,4),3^(4))(3^(5,5),3)(5^(6,6),5,5)(5,1)')
        q=di.which(high,True)
        self.aligned(q.y(),high)
        for t in [(1,2),(1,2,1),(1,3),(1,3,6),(1,4)]:
            y=interior.construct(False,q,t)
            b=interior.construct(True,q,pair('y',t)[1])
            self.assertEqual(interior.locate(False,y),(q,t,True))
            self.aligned(y,b)

    def test_multi(self):
        from experimental import multik, aheads
        for d in (0,1,3):
            y=(1,3,6)
            b=pair('y',y)[1]
            for i in (2,3,5):
                for lib,op in ((multik,"many"),(aheads,"same-high")):
                    a=lib.anchor(False,d,i)
                    c=lib.anchor(True,d,i)
                    self.aligned(a,c)
                    self.assertEqual(explicit(compute(op,f"{d},{i}",compact=True)['bt']),show_bt(c))
                for tail in (None,(),(d,0)):
                    self.aligned(multik.build(False,d,i,(y,()),tail),multik.build(True,d,i,(b,()),tail))
                    self.aligned(aheads.build(False,d,((i,y),(1,(1,))),((1,),()),tail),
                                 aheads.build(True,d,((i,b),(1,((),))),(((),),()),tail))
            for op,f in (("many",multik.top),("same-high",aheads.summit)):
                self.aligned(f(False,d),f(True,d))
                self.assertEqual(explicit(compute(op,f"{d},*",compact=True)['bt']),show_bt(f(True,d)))
if __name__=="__main__":unittest.main()
