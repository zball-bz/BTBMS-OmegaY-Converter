"""高位四位词的分界、真实重开和读回。"""
from __future__ import annotations
import unittest
from collections import Counter

from convert import compute, pair
from experimental.three import Three,total,letter
from experimental.paid_four import Paid
from experimental.paid_ports import reserve
from experimental.paid_return import reenter,reopen
from experimental.paid_profile import audit,arm
from experimental.positive_triangle import Triangle
from full.four import Four,end,neighbors
from full.four_words import Row
from full.lower_row import Bundle,Batch
from full.plateau import Plateau
from full.plateau_head import Head
from full import grades as gr,weak_y as w
from full.third_repeat import Equal
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt

class FourTests(unittest.TestCase):
    def both(self,q):
        y=q.y()
        b=q.bt()
        self.assertTrue(w.standard(y))
        self.assertTrue(bt_standard(b))
        self.assertEqual(pair("y",y,roundtrip=True)[1],b)
        self.assertEqual(pair("bt",b,roundtrip=True)[0],y)

    def test_rows(self):
        for a in (1,2,3,4):
            old=()
            for b in range(1,total(a)+1):
                T=end(a,b)
                self.assertFalse(w.standard((1,a,b,T+1)))
                for c in range(1,T+1):
                    q=Four(a,b,c)
                    f=q.form()
                    self.assertGreater(f,old)
                    self.assertEqual(Four.from_form(f),q)
                    self.assertEqual(Four.from_y(q.y()),q)
                    if c<=b+1:self.assertEqual(f,Row(a,b,c).form())
                    old=f

    def test_dispatch(self):
        for a,b,c in ((2,4,7),(3,9,11),(4,6,10),(4,11,13),(4,11,18),(4,11,19),
                      (4,11,20),(4,11,26),(4,16,65),(4,18,88),(5,18,60),(5,18,61),(5,34,311)):
            q=Four(a,b,c)
            self.both(q)
            ans=compute("four",",".join(map(str,q.y())))
            self.assertEqual(ans["bt"],show_bt(q.bt()))
            self.assertEqual(compute("four-bt",ans["bt"])["y"],ans["y"])

    def test_maximum(self):
        self.assertEqual([end(4,k) for k in (11,17,18,19,20)],[30,77,90,106,126])
        self.assertEqual(Four.parse("5,34,*").c,315)
        self.assertEqual(Row.parse("5,34,*").c,35)
        for d in range(1,7):
            a=d+2
            H=Three(a,1).top
            for t in (0,d):
                q=Four.parse(f"{a},{H+t+1},*")
                self.assertEqual(q.form(),((),((0,(d,())),(0,(t,())),(0,letter(1,t)))))
                self.both(q)
        with self.assertRaises(ValueError):Four.parse("1,4,4,5")
        with self.assertRaises(ValueError):Four.parse("4,11,31")

    def test_large(self):
        a=10**10+2
        q=Four(a,total(a)//2,total(a)+3)
        self.assertEqual(Four.from_form(q.form()),q)
        self.assertIn("{",gr.format_compact(q.form()))
        self.assertEqual(Four.parse(f"{a},{q.b},*").c,q.maximum)

    def test_nearby(self):
        for a,b,c in ((4,11,13),(4,16,65),(3,10,34),(4,18,89)):
            q=Four(a,b,c)
            self.assertEqual(neighbors(True,q.bt()),(q,))
            self.assertEqual(neighbors(False,q.y()+(1,)),(q,Four(a,b,c+1)))
            self.assertEqual(neighbors(True,q.bt()+((),)),(q,Four(a,b,c+1)))

    def test_reopen(self):
        st=Counter()
        reenter(12,st)
        reopen(Paid(4,11,18),3,12,st)
        self.assertEqual(st["second_root"],1)
        self.assertGreater(st["seam"],0)
        self.assertGreater(st["clone"],0)
        self.assertGreater(st["payments"],0)

    def test_marks(self):
        st=Counter()
        for v in (Paid(3,6,9),Paid(3,6,10),Paid(4,11,13),Paid(4,11,23),Paid(5,18,60),Paid(5,18,61)):
            if v.z.phase=="-":self.assertTrue(v.active)
            reserve(v,5,4,st)
            audit(v,3,st)(arm(v,3),())
            self.assertEqual(Triangle(v.tab).form(),v.f)
        self.assertEqual(st['awake'],24)
        self.assertGreater(st["drop"],0)
        self.assertGreater(st["stop"],0)

    def test_repeat(self):
        for b in (6,9,11,14,15,16,17,18,20):
            z=Equal(4,b,0)
            self.both(z)
            for k in (1,2):
                self.assertEqual(w.step(z.y(),k),Equal(4,b,k+1).y())
                self.assertEqual(bt_step(z.bt(),k),Equal(4,b,k+1+int(14<=b<=17)).bt())

    def test_rows_with_groups(self):
        for a,S in ((4,(17,16,16,13,9,6)),(5,(27,27,22,18,15,7))):
            q=Bundle(a,S,a+1)
            self.both(q)
            for k in (2,3):
                z=Batch(a,S,k)
                self.assertEqual(bt_step(q.bt(),k-1),z.bt())
                self.assertEqual(w.step(q.y(),k-1),z.y())
                self.both(z)
                self.both(Batch(a,S,k,3))

    def test_plateau(self):
        for c in (1,4,5,17,18,56,77,78,154,371,372):
            q=Plateau(2,2,c)
            self.assertEqual(q.y(),(1,4,17,77,c))
            self.both(q)
        for c in (34,313):
            self.both(Head((3,2),2,c))

if __name__=='__main__':unittest.main()
