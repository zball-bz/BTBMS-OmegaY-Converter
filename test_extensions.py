"""闭材料、较低活动档的第二次数串，以及混合标叶的回归。"""
import unittest

import test_high
from test_high import explicit
from convert import compute, pair
from experimental import diagonal, p_price
from experimental import pocket_insert as ports
from experimental.relay_rows import Relay
from experimental.subrelay import Cascade,Crest
from full import calibrated as ca,closed_fees as cf, marked_cuts as mc,ordinal_y as oy, weak_y as w
from full.normal_y import normalize
from low.native_bt import bt_step,show_bt


class Extensions(unittest.TestCase):
    aligned=test_high.HighTests.aligned

    def test_upper_branches(self):
        for v,r in [((2,),1),((2,),2),((3,3,2),2),((5,4),3)]:
            t=diagonal.Point(v,r)
            for j in (1,2,3):
                z=Relay(v,r-1,(v[-1]-1,)*j)
                self.assertEqual(w.step(t.y(),j),z.y())
                self.assertLess(bt_step(t.bt(),j+1),z.bt())
                self.assertLess(z.bt(),bt_step(t.bt(),j+2))
                self.aligned(z.y(),z.bt())

    def test_relay(self):
        for v,r,k,tail in [((2,),0,1,(0,)),((3,2),2,1,(1,1,0)),((3,3),3,2,(2,1)),((6,5),0,3,(3,3,2)),((5,),2,2,(1,0,0))]:
            for plus in (True,False):
                if not plus and not tail[-1]:continue
                q=Relay(v,r,tail,plus)if k==v[-1]-1 else Cascade(v,r,k,tail,plus)
                self.aligned(q.y(),q.bt())
            if k<v[-1]-1:
                q=Crest(v,r,k)
                self.aligned(q.y(),q.bt())

    def test_marks_and_limits(self):
        for z in (mc.Cut((),(2,1,0)),mc.Cut((4,3),(2,1,0)),mc.Cut((),(2,1,0),bare=3),mc.Cut((3,2),(),bare=4),mc.Cut((2,),(1,1),bare=2),mc.Cut((2,2,0),(),bare=2)):
            for q in (z,z.limit()):self.aligned(q.y(),q.bt())
            q=z.limit()
            for j in (0,1,3):
                self.aligned(w.step(q.y(),j),bt_step(q.bt(),j))
        for z in (mc.Cut((3,2),(1,1,0),(0,0)),mc.Cut((5,),(4,3,2),(2,2,1)),mc.Cut((),(7,4,2,1),(1,0,0,0))):
            self.aligned(z.y(),z.bt())

    def test_pocket(self):
        for d in [1,2,4,9]:
            r=cf.root(True,d)
            t=cf.root(False,d)
            self.aligned(t,r)
            self.aligned(cf.after(False,d),cf.after(True,d))
            for j in range(5):
                u=cf.orbit(False,d,j)
                b=cf.orbit(True,d,j)
                self.assertLess(bt_step(r,j),b)
                self.assertLess(b,bt_step(r,j+1))
                self.assertEqual(u,w.step(t,j))
                self.aligned(u,b)

    def test_lifting(self):
        for d in [1,2,5]:
            for y in [(),(1,1,1),(1,2),(1,2,1),(1,3),(1,4),(1,4,4),(1,4,5),(1,4,5,2,6,9),(1,4,5,2,6,9,10,14,17)]:
                a=cf.build_y(d,y)
                self.assertEqual(normalize(p_price.raw(d,oy.thin(y))),a)
                self.assertEqual(cf.floor(False,d,a),(y,True))
                b=pair("y",y,roundtrip=True)[1]
                z=cf.build_bt(d,b)
                self.assertEqual(cf.floor(True,d,z),(b,True))
                self.aligned(a,z)
                self.assertEqual(ca.compare(a+(1,),z),1)

    def test_limit_excluded(self):
        with self.assertRaises(ValueError):cf.build_bt(1,cf.root(True,1))
        with self.assertRaises(ValueError):cf.build_y(1,cf.root(False,1))

    def test_pocket_port(self):
        p=ports.Replay.start(2,(1,2),m=3)
        p.allocate(4)
        p.fire(3)
        p.fire(6)
        p.add(4,(3,))
        p.fire(3,8,ports.one(3,2))
        p.close(3)

    def test_compact(self):
        for op,s in [("relay","3,2@2/1,1,0"),("relay","3,2@2/1,1-"),("relay","4,3@2/1/1-"),("relay","6@3/2/*"),("marks","7,4@3,2/2,1"),("marks","1,0/b2"),("marks","4,1/0,0"),("pocket","4"),("pocket","5@2"),("pocket","7@I")]:
            a=compute(op,s,compact=True)
            self.assertEqual(explicit(a["bt"]),compute(op,s)["bt"])
            self.assertEqual(compute("bt",explicit(a["bt"]))["result"],a["y"])
            self.assertEqual(compute("y",a["y"])["result"],explicit(a["bt"]))

if __name__=="__main__":unittest.main()
