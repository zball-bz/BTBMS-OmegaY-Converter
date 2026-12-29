"""多层、重复、旧根及各支的回归测试。"""
from __future__ import annotations
import unittest
from collections import Counter
from random import Random

from convert import compute,pair
from experimental.tip_row import TipRow,maximum
from experimental.tip_again import TipPath,Tip
from experimental.repeated_tip import Repeat,After
from experimental.repeated_tip_ports import ports
from experimental.repeated_tip_checks import phys
from experimental.tip_again_cover import setup,full
from experimental.tip_path_checks import start as tip_start
from experimental.fork_forest import Forest
from experimental.fork_forest_cover import State,raw_y
from experimental.fork_forest_checks import Observer
from experimental.fork_prefix import Lift
from experimental.fork_series import Block,Series
from experimental.fork_tail import Tail
from experimental.early_prices import Early,Edge
from experimental.fan import Fan
from experimental.fan_return import Return
from experimental.spine import Spine
from experimental.spine_cover import start
from experimental.spine_marks import init,image,check
from experimental.spine_checks import Menus
from experimental.three import Three,total
from full import weak_y as w,raw_steps as raw,grades as gr,calibrated as ca
from full.embedding import bt_standard
from low.native_bt import show_bt
from low.bridge import show_y
from test_high import explicit


class Routes(unittest.TestCase):
    def both(self,q,locate=False):
        y,b=q.y(),q.bt()
        self.assertTrue(w.standard(y))
        self.assertTrue(bt_standard(b))
        self.assertEqual(pair('y',y,roundtrip=True)[1],b)
        self.assertEqual(pair('bt',b,roundtrip=True)[0],y)
        self.assertEqual(ca.compare(y,b),0)
        if locate:
            self.assertEqual(compute('locate-bt',show_bt(b))['result'],show_y(y))
            self.assertEqual(explicit(compute('locate-y',show_y(y),compact=True)['result']),show_bt(b))

    def test_all_tip_rows(self):
        for a in range(2,11):
            self.assertFalse(w.standard((1,a,a+1,maximum(a)+1)))
            prev=()
            for c in range(1,maximum(a)+1):
                t=TipRow(a,c)
                self.assertEqual(TipRow.read_form(t.form()),t)
                self.assertLess(prev,t.form())
                self.both(t,locate=a<=4)
                prev=t.form()
        a=10**45
        for c in (1,2,3,a,a+1,a+2,2*a+1):
            q=TipRow(a,c)
            self.assertEqual(TipRow.read_form(q.form()),q)
            self.assertEqual(compute('tip-row',f'{a},{c}',compact=True)['maximum'],2*a+1)


    def test_repeat(self):
        for d in range(4):
            q=After(d)
            self.both(q)
            for r in range(1,4):
                a=Repeat(d,r)
                self.both(a)
                self.assertEqual(w.step(q.y(),r),a.y())
                self.assertLess(gr.step(q.form(),r-1),a.form())
                self.assertLess(a.form(),gr.step(q.form(),r))
                st=Counter()
                for n in range(4):
                    self.assertEqual(w.step(a.y(),n),a.raw(n))
                    self.assertEqual(gr.step(a.form(),n),a.code(n))
                    phys(a.code(n),d,n+1,r,st)
                ports(d,r,2,st)
                self.assertEqual(st['renew'],2*(r-1))

    def test_tips_and_marks(self):
        st=Counter()
        for d in (0,1,2):
            t=Tip(d,d+1)
            for n in range(3):
                z=setup(t,n,cert=True).verify(st)
                self.assertEqual(raw.step(t.table(),n),full(z))
                for k in (1,2,0,2,0,0):
                    if not z.a:break
                    old=full(z)
                    z=z.advance(k).verify(st)
                    self.assertEqual(raw.step(old,k),full(z))
        for spec in ('1/1','2/2,1','3/3,2/2,1','2/2,1/3,1'):
            q=TipPath.parse(spec)
            self.both(q,True)
            self.assertEqual(compute('tip-path',q.label())['bt'],show_bt(q.bt()))
            if q.m:
                z=tip_start(q,2).verify(st)
                self.assertEqual(full(z),raw.step(q.table(),2))
            else:
                k=q.branch(2)
                self.assertEqual(w.step(q.y(),2),k.y())
                self.assertEqual(gr.step(q.form(),2),k.form())
        with self.assertRaises(ValueError):compute('tip-path','0/0/1,0')
        self.assertNotEqual(pair('y',(1,3,4,2,5,8))[1],TipPath(0,(0,),1,0).bt())


    def test_spine_fees(self):
        for spec in ('3,1,2/2,1,1,1/1,0,0','2,1,1,1/1/1,0,0/0',
                     '4,1,0,2/2/2,1,1/1,0,0/0','7,1,0,5/5,2,4/3,1,1,1/1,0,0'):
            q=Spine.parse(spec)
            self.both(q,locate=True)
            self.assertEqual(q,Spine.read_form(q.form()))
            self.assertEqual(q,Spine.read_table(q.table()))
            self.assertEqual(compute('spine',spec)['y'],show_y(q.y()))
            if not q.steps[-1].plain:
                for n in range(3):
                    z=q.branch(n)
                    self.assertEqual(z.table(),raw.step(q.table(),n))
                    self.both(z)
            u=start(q,2)
            marks=init(u)
            st=Counter()
            for k in (2,1,0,0,1,0):
                u.verify(st)
                check(u,marks,st)
                marks=image(u,k,marks)
                u=u.move(k)
            u.verify(st)
            test=Menus(q,2)
            f=gr.step(q.form(),2)
            self.assertEqual(f,((),)+test.menu((),0,0)[-1])
            test.scan(f,st)
            self.assertGreater(st['changes'],0)
            self.assertGreater(st['inherited'],0)

    def test_independent_packets(self):
        st=Counter()
        for spec in ('0/0,0/0,0','0/0,0,0/0,0,0@1','1/1,1,1/0,0@2,1','2/2,2,1,2/0,0,1@3,2'):
            q=Forest.parse(spec)
            self.both(q,locate=True)
            self.assertEqual(q,Forest.read(True,q.bt()))
            self.assertEqual(q,Forest.read(False,q.y()))
            self.assertEqual(compute('fork-forest',spec)['y'],show_y(q.y()))
            u=State.make(q)
            for k in (2,1,0,1,2,0,1):
                u.check(st)
                old=raw_y(u)
                u=u.advance(k)
                self.assertEqual(raw.step(old,k),raw_y(u))
            test=Observer(q,2)
            test.check(test.t,st)
        self.assertGreater(st['exempt'],0)


    def test_addresses(self):
        for op,kind,s in (
            ('fan',Fan,'2/0,3+2/0,3.1,2+1/0,3.1,2.2,1+0'),
            ('fan-return',Return,'2/0,2+1/0,2.1,1+0=2'),
            ('fan',Fan,'1/0,2+1/0,1/0,1.1,0'),
        ):
            q=kind.parse(s)
            self.both(q,True)
            self.assertEqual(compute(op,s)['y'],show_y(q.y()))
            self.both(Lift((4,),q))
        for c in range(110,113):
            y=(1,4,20,c)
            b=pair('y',y,roundtrip=True)[1]
            self.assertEqual(pair('bt',b)[0],y)
        self.both(Early((3,2),1,2,0))
        self.both(Edge((2,2)))
        self.both(Tail.parse('4,3|2/1,1,0,2/0,0,1/*@2,1,0'))

    def test_remaining_three_branches(self):
        for a in range(2,7):
            for b in range(1,total(a)+1):
                q=Three(a,b)
                if q.spec()[0]not in ('crest','tip','diagonal','flat'):continue
                for m in range(4):
                    y=w.step(q.y(),m)
                    v=pair("y",y,roundtrip=True)[1]
                    self.assertEqual(pair("bt",v)[0],y)

if __name__=='__main__':unittest.main()

