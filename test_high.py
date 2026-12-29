"""对高位公式、区间和旧配对反例的回归测试。"""
import json
import re
import unittest
from itertools import combinations_with_replacement
from random import Random

from convert import compute, pair
from experimental import active_legacy as legacy, dormant, v_pair_branches as vb
from experimental.active_points import Active, locate_active
from experimental.diagonal import Point
from experimental.dormant_diagonal import Tag, locate
from full import calibrated as ca, mass_y, polynomial_y as fast, weak_y as y
from full.embedding import bt_standard
from low import bridge
from low.native_bt import bt_step, parse_bt, show_bt


def explicit(s):
    return re.sub(r"(\(\d+,\d+\))\{(\d+)\}",lambda m:m[1]*int(m[2]),s)


class HighTests(unittest.TestCase):
    def aligned(self,s,b):
        self.assertTrue(y.standard(s))
        self.assertTrue(bt_standard(b))
        self.assertEqual(ca.compare(s,b),0)
        self.assertTrue(ca.compatible(s,b))
        self.assertEqual(pair("y",s,roundtrip=True)[1],b)
        self.assertEqual(pair("bt",b,roundtrip=True)[0],s)
        a=compute("locate-y",bridge.show_y(s),compact=True)
        c=compute("locate-bt",show_bt(b))
        self.assertEqual(explicit(a["result"]),show_bt(b))
        self.assertEqual(c["result"],bridge.show_y(s))
        self.assertTrue(a["exact"] and c["exact"])

    def test_example(self):
        cases=[
         ("1,4,5,2,6,10","(0)(1^(2,2)(2,1),1^(2,2),1)"),
         ("1,4,17,18,2,6,23,40","(0)(1^(2,2)(2,2))(2^(3,3)(3,2),2^(3,3),2)"),
         ("1,4,5,2,6,9,20","(0)(1^(2,2)(2,1),1^(2,2))(2^(3,3)(3,1),2^(3,3)(3))"),
         ("1,4,2,6,4,10,8","(0)(1^(2,2)(2))(1,1,1)"),
         ("1,4,3,11,10","(0)(1^(2,2)(2))(1^(3,3),1^(3))"),
         ("1,4,5","(0)(1^(2,2)(2))(2)"),
         ("1,4,4","(0)(1^(2,2)(2))(1^(3,3)(3))"),
        ]
        for a,b in cases:self.aligned(bridge.parse_y(a),parse_bt(b))

    def test_tags(self):
        for d,r,v in [(0,3,(0,)),(1,2,(0,)*4),(1,5,()),(2,3,(2,1,0)),(3,2,(2,1,1)),(8,1,(7,7,2))]:
            q=Tag(d,r,v)
            self.assertEqual(locate(False,q.y(),verify=True),(q,True))
            self.assertEqual(locate(True,q.bt(),verify=True),(q,True))
            self.aligned(q.y(),q.bt())
        for d in (1,2,5):self.aligned(*dormant.tip(d))

    def test_copies(self):
        for v in [(2,0),(1,1,1),(3,1),(4,3,2,0,0),(20,6,4,4)]:
            for r in (0,1,3):
                q=Point(v,r)
                self.aligned(q.y(),q.bt())

    def test_active(self):
        for v,r,k in [((2,),0,1),((2,),3,1),((3,2),1,1),((3,3),2,2),((6,4,3),0,1),((6,4,3),3,2)]:
            q=Active(v,r,k)
            self.aligned(q.y(),q.bt())
            self.assertEqual(compute("normalize-y",bridge.show_y(q.raw()))["result"],bridge.show_y(q.y()))
            for bt in [False,True]:
                self.assertEqual(locate_active(bt,q.at(bt),q.parent),(k,True))
            for j in (0,1,3):self.assertEqual(bt_step(q.bt(),j),q.run(j))

    def test_raw_branches(self):
        for d,k,j in [(1,1,2),(2,1,1),(3,2,3),(8,5,4)]:
            s,t=vb.point(d,k,j),vb.mark(d,k,j)
            self.aligned(s,t)
            self.assertLess(vb.tower(d,k,j),t)
            self.assertLess(t,vb.tower(d,k,j+1))

    def test_weaker_tails(self):
        a="1,4,2,6,4,9,14,16,4,8,4"
        b="(0)(1^(2,2)(2))(1,1)(3^(4,1))(1,1)(5,5,5)(1,1)"
        self.assertEqual(compute("y",a,roundtrip=True)["result"],b)
        self.assertEqual(compute("bt",b,roundtrip=True)["result"],a)
        p=Active((4,3),1,1)
        ab=p.y()+(1,1)
        ba=p.bt()+((),())
        self.assertEqual(pair("y",ab,roundtrip=True)[1],ba)
        self.assertEqual(pair("bt",ba,roundtrip=True)[0],ab)

    def test_compact(self):
        for op,term in [('active','3,2@1/1'),('active','8,5@2/3'),('anchor','4,4,3,0@2'),('tag','3,2/3,2,0'),('raw-branch','4,2,3'),('ledge','5')]:
            a=compute(op,term,compact=True)
            self.assertEqual(compute(op,term)["bt"],explicit(a["bt"]))
            json.dumps(a)
        q=compute("active",str(10**44)+"@1/11",compact=True)
        self.assertIn(str(10**44),q["bt"])
        self.assertTrue(y.standard(bridge.parse_y(q["y"])))

    def test_excludes(self):
        for d in (1,2,4):
            a=Active((d+1,),1,1)
            cap=a.bt()[:2]
            self.assertEqual(ca.compare(a.y(),cap),1)
            self.assertEqual(ca.compare(a.parent.y(),cap),-1)
            t=compute("root",str(d),compact=True)
            self.assertEqual(t["rank_comparison"],1)
            self.assertFalse(t["exact"])
            query=compute("locate-bt",show_bt(cap))
            from experimental import m_scale
            floor=m_scale.standard(d)
            self.assertTrue(query["exact"])
            self.assertEqual(query["result"],bridge.show_y(floor))
            self.assertEqual(ca.compare(floor[:-1]+(floor[-1]-1,),cap),-1)
            self.assertEqual(ca.compare(floor+(1,),cap),1)
            self.assertLess(floor,a.y())
        self.assertEqual(ca.compare((1,4,5,2,6,10),parse_bt("(0)(1^(2,2)(2)(2))")),1)
        self.assertTrue(legacy.witness())

    def test_pure_and_single(self):
        from experimental import m_scale, m_tariff, single_packet
        from full.barriers import high_cut
        for d in (0,1,2,5,8):
            for r,op in enumerate(("single-bare","pure")):
                word=high_cut(False,d,r)
                term=high_cut(True,d,r)
                self.aligned(word,term)
                self.assertEqual(explicit(compute(op,str(d),compact=True)["bt"]),show_bt(term))
                self.assertEqual(compute(op,str(d))["y"],bridge.show_y(word))
            self.assertEqual(y.step(m_scale.raw(d),0,check=False),m_scale.raw(d)[:-1])
            self.assertEqual(m_scale.mark(d),m_tariff.bound(d))
            self.assertEqual(high_cut(False,d,0),single_packet.point(d))
            for j in (0,1,2):
                self.assertEqual(bt_step(m_tariff.bound(d),j),m_tariff.branch(d,j))
        self.assertEqual(m_scale.points(1,1)[0],4)
        for d in (0,1):
            c=m_scale.cover(d,1,True)
            for n in (0,2,1,0,1):
                if c.y:c,_=c.move(n,check=True)
        self.assertIn(str(10**48+1),compute("pure",str(10**48),compact=True)["bt"])

    def test_order(self):
        g=[]
        for d in (1,2,3):
            for r in range(3):
                v=(d+1,)
                g.append(Point(v,r))
                if not r:
                    for s in (1,2):
                        for z in [(0,),(0,0,0),(1,),(d,0)]:g.append(Tag(d,s,z))
                for k in range(1,d+1):
                    g.append(Active(v,r,k))
        pairs=sorted((a.y(),a.bt())for a in g)
        for (u,b),(v,c) in zip(pairs,pairs[1:]):
            self.assertLess(u,v)
            self.assertLess(b,c)
            self.assertEqual(ca.compare(u,c),-1)
            self.assertEqual(ca.compare(v,b),1)

    def test_large_mass(self):
        for k in range(1,6):
            for d in (1,17,32,68):
                self.assertEqual(fast.product(k,d),mass_y.band(fast.chain(k),0,d))
        rng=Random(347)
        for _ in range(24):
            v=tuple(sorted((rng.randint(0,8) for i in range(rng.randint(1,4))),reverse=True))
            s=Point(v,rng.randrange(3)).y()
            self.assertEqual(y.encode(s),fast.unpack(s,check=True)[0])
        for e in (10**12,10**50):
            p=Point((e,e-1,3),1)
            self.assertEqual(ca.locate(False,p.y()),(p,True))

if __name__=="__main__":
    unittest.main()

