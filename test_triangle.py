"""连续初段、改动过的早格以及正三角候选的独立检验。"""
from __future__ import annotations
import unittest
from random import Random
from convert import compute,pair
from experimental import cold_letters as cold,delta_letters as delta
from experimental.positive_triangle import Triangle,translate,maximum,atom_count
from experimental.positive_checks import entries
from experimental.constant_path import Ribbon
from experimental.terminal_path_checks import gates
from experimental.constant_path_checks import random_path
from full import grades as gr,weak_y as w
from full.four import Four
from low.native_bt import parse_bt,bt_step,_word,show_bt

class TriangleTests(unittest.TestCase):
    def test_inner_letters(self):
        u=(1,3,8,9,2,5,13,21,24,32,40)
        v=parse_bt("(0)(1^(2,1^(3,1),1^(3)(3)))")
        for y,b in ((delta.Y_TOP,delta.B_TOP),(cold.Y_TOP,cold.B_TOP),(u,v)):
            self.assertEqual(delta.predict(y),b)
            self.assertEqual(delta.invert(b),y)
            self.assertEqual(pair('y',y,roundtrip=True)[1],b)
            self.assertEqual(pair('bt',b,roundtrip=True)[0],y)
        for j in range(1,5):
            f=delta.predict(w.step(delta.Y_TOP,j))
            self.assertLess(bt_step(delta.B_TOP,j+1),f)
            self.assertLess(f,bt_step(delta.B_TOP,j+2))

    def test_row_price(self):
        for a in (2,3,4):
            for t in entries((1,a),4):
                q=Triangle.from_y(t)
                f=q.form()
                self.assertEqual(Four.from_y(t).form(),f)
                self.assertEqual(maximum(t[:-1]),Four.from_y(t).maximum)
                self.assertEqual(atom_count(f),len(tuple(_word(gr.decode(f)))))

    def test_interval_check(self):
        former=()
        for t in entries((1,3),5,7):
            q=Triangle.from_y(t)
            self.assertEqual(q.bt(),cold.predict(t))
            self.assertGreater(q.form(),former)
            former=q.form()
            self.assertEqual(Triangle.from_form(former).y(),t)

    def test_reuse(self):
        u,v=(1,4,16,66,154),(1,4,16,66,183)
        for y in (u,v):
            b=translate(y)
            self.assertEqual(translate(b,True),y)
            self.assertEqual(pair("y",y,roundtrip=True)[1],b)
            a=Ribbon.read(False,y)
            self.assertEqual(Ribbon.read(True,b),a)
            self.assertEqual(a.bt(),b)
        self.assertLess(translate(u),translate(v))
        self.assertGreater(len(translate(u)),len(translate(v)))

    def test_constant(self):
        r=Random(2254)
        for _ in range(18):
            z=random_path(r.randint(1,4),r.randint(3,7),r)
            b=z.bt()
            y=z.y()
            self.assertEqual(translate(y),b)
            self.assertEqual(translate(b,True),y)
            self.assertEqual(pair("y",y,roundtrip=True)[1],b)
            self.assertEqual(pair("bt",b,roundtrip=True)[0],y)

    def test_final_changes(self):
        for u in gates(1,2):
            self.assertEqual(Triangle(u.table()).form(),u.form())

    def test_price_repair(self):
        y=(1,4,19,44,112,361,362)
        log=[]
        f=Triangle.from_y(y).form(log)
        self.assertEqual(sum(v[0]=="restore"for v in log),2)
        self.assertEqual(sum(v[0]=="project"for v in log),2)
        t=gr.decode(f)
        q=compute("rising-bt",show_bt(t))
        self.assertEqual(q["y"],",".join(map(str,y)))
        self.assertTrue(q["roundtrip"])
        self.assertFalse(q["exact"])

    def test_tip_and_reopen(self):
        for y in ((1,3,6,11,14,15),(1,3,6,11,15,16),(1,3,8,19,41,42),(1,4,11,25,45),
                  (1,4,13,35,84,184,186),(1,4,6,11,22,44,45)):
            b=translate(y)
            self.assertEqual(translate(b,True),y)
            if y<=cold.Y_TOP:self.assertEqual(b,cold.predict(y))

    def test_domain(self):
        for y in ((),(1,),(1,2),(1,3)):
            self.assertEqual(translate(translate(y),True),y)
        for y in ((1,4,3),(1,3,8,8),(1,3,11),(1,4,10,8,9)):
            with self.assertRaises(ValueError):translate(y)
        b=translate((1,4,6,7,8))
        self.assertIsNone(Triangle.from_form(gr.encode(b),limit=4))
        self.assertEqual(Triangle.from_form(gr.encode(b),limit=5).y(),(1,4,6,7,8))

if __name__=='__main__':unittest.main()
