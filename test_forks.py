from __future__ import annotations
import unittest
from random import Random

from convert import compute,pair
from experimental.fork_series import Series, Block
from experimental.fork_rows import Row
from experimental.single_rows import OneList
from experimental.alias_branches import AliasBranch
from experimental.three import Three,total
from experimental.fork_series_cover import start,samples
from experimental.fork_series_checks import sweep
from experimental.fork_rows_cover import seed
from experimental.three_checks import transport
from full import raw_steps as raw, weak_y as w, grades as gr, fork_cuts as fc, calibrated as ca
from full.embedding import bt_standard
from low.native_bt import show_bt
from low.bridge import show_y
from test_high import explicit

class ForkTests(unittest.TestCase):
    def check(self,z,*,locate=False):
        t=z.y()
        b=z.bt()
        self.assertTrue(w.standard(t))
        self.assertTrue(bt_standard(b))
        self.assertEqual(pair("bt",b,roundtrip=True)[0],t)
        self.assertEqual(pair("y",t,roundtrip=True)[1],b)
        self.assertEqual(ca.compare(t,b),0)
        if locate:
            self.assertEqual(compute("locate-bt",show_bt(b))['result'],show_y(t))
            self.assertEqual(explicit(compute("locate-y",show_y(t),compact=True)['result']),show_bt(b))

    def test_three_true_branches(self):
        for a in range(3,8):
            for b in range(a+2,Three(a,1).top-2*(a-3)-1):
                v=Three(a,b)
                name,i,j,k=v.spec()
                for n in (1,2,3):
                    y=w.step(v.y(),n)
                    if name=="rep":t=Row.rep_branch(v,n)
                    elif name=="alias":t=AliasBranch(v.d,j-1,n)
                    else:t=Series.from_three(v).branch(n)
                    self.assertEqual(y,t.y())
                    if a<=5:self.check(t)
                    self.assertEqual(fc.from_form(t.form()).y(),y)

    def test_one_list(self):
        for a in (OneList(3,(3,3,2,2,0)), OneList(1,(1,0)),OneList(2,(1,1,0,0),2)):
            self.check(a,locate=True)
        self.assertEqual(compute('one-list','1,2/1,0',compact=True)['y'],'1,4,12,20')

    def test_fork_rows(self):
        for d,j,h in ((1,1,(0,0)),(2,2,(1,0)),(2,2,(1,1)),(3,3,(2,1,0))):
            for i in range(j-1,d+2):
                z=Row(d,j,h,i)
                self.check(z,locate=True)
                if z.plus:
                    v=Series.from_row(z)
                    self.assertEqual(v.y(),z.y())
                    self.assertEqual(v.form(),z.form())
                    for m in (0,2):
                        y=w.step(z.y(),m)
                        self.assertEqual(v.branch(m).y(),y)
                        self.check(v.branch(m))
                elif z.alias:seed(z,2,cert=False).check()
                else:self.assertEqual(z.lowered(3).y(),w.step(z.y(),3))
        self.assertEqual(compute('fork-row','2,2,1/1,0')['y'],'1,5,22,90')

    def test_series(self):
        for d in (0,1,2,4):
            for v in samples(d,9,2,22):
                self.check(v)
                self.assertEqual(Series.read(True,v.bt()),v)
                self.assertEqual(Series.read(False,v.y()),v)
                self.assertEqual(Series.parse(v.label()),v)
                if v.end:
                    self.assertEqual(v.branch(2).y(),w.step(v.y(),2))
                    self.assertEqual(explicit(compute('fork',v.label()+"@2",compact=True)['bt']),show_bt(v.branch(2).bt()))
        t=Series.parse('2/1,1,0,2/0,0,1/0,0+')
        self.assertEqual(t.y(),(1,5,22,91,371,1566,7244,38640))
        self.check(t,locate=True)
        self.assertEqual(t.branch(0).y(),t.y()[:-1])
        with self.assertRaises(ValueError):Series.parse("2/1,1,2/1,1,2+")
        with self.assertRaises(ValueError):Series.parse("2/1,0,1/1,1,2/*")

    def test_raw_steps(self):
        rng=Random(841)
        for y in ((1,3,5),(1,3,8,9,2,5,13,21,25),(1,6,40,301,2566),(1,5,22,95),(1,10**15,2*10**15)):
            for _ in range(26):
                if not y:break
                n=rng.choice((0,0,1,2)) if len(y)<15 else 0
                t,profiles=w.packed(y)
                L=raw.Lookup(t)
                for i,p in enumerate(profiles[:len(y)-1]):
                    for h in t[-1]:
                        self.assertEqual(L.floor(i,h),p.floor(h))
                        self.assertEqual(L.floor(i,h,True),p.floor(h,strict=True))
                y=w.step(y,n)
                self.assertEqual(raw.step(t,n),w.encode(y))

    def test_support(self):
        self.assertGreater(sweep(1,2)['drop'],0)
        self.assertGreater(transport(2)['rep_retain'],0)
        v=Series.parse("2/1,1,0,2/0,0,1/0,0+")
        z=start(v,2)
        self.assertGreater(len(z.f),len(z.pos))
        for n in (2,1,0,1):
            z=z.move(n)
            z.check()

if __name__=="__main__":unittest.main()
